"""Hybrid search: keyword and vector rankings merged with reciprocal rank fusion."""

import re
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Self

import sqlite_vec

from fl_docs.build import load_vectors
from fl_docs.embed import Embedder

MODES = ("hybrid", "keyword", "vector")
MAX_LIMIT = 25
MAX_QUERY_CHARS = 1000
CANDIDATES = 50
RRF_K = 60
MAX_PER_PAGE = 2
# title, breadcrumb, keywords, text
FTS_WEIGHTS = "4.0, 4.0, 2.0, 1.0"
STOPWORDS = frozenset(
    "a an and are as at be by can do does for from how i if in is it my of on or that the "
    "there this to use what when where which why will with you your fl studio".split()
)


@dataclass(frozen=True)
class Result:
    page: str
    breadcrumb: str
    url: str
    text: str
    score: float


@dataclass(frozen=True)
class StoredPage:
    path: str
    title: str
    category: str
    url: str
    markdown: str


class SearchIndex:
    def __init__(self, path: Path, embedder: Embedder) -> None:
        if not Path(path).is_file():
            raise FileNotFoundError(f"No index at {path}. Run `fl-docs build` first.")
        self._embedder = embedder
        # The MCP server may answer from worker threads; this connection only ever reads.
        self._db = sqlite3.connect(
            f"{Path(path).resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False
        )
        load_vectors(self._db)
        built_with = self._db.execute("SELECT value FROM meta WHERE key = 'model'").fetchone()[0]
        if built_with != embedder.name:
            self.close()
            raise ValueError(
                f"Index uses model {built_with}, not {embedder.name}. Run `fl-docs build` again."
            )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._db.close()

    def search(self, query: str, limit: int = 6, mode: str = "hybrid") -> list[Result]:
        query = query.strip()
        if not query or len(query) > MAX_QUERY_CHARS:
            raise ValueError(f"Query must be 1 to {MAX_QUERY_CHARS} characters")
        if not 1 <= limit <= MAX_LIMIT:
            raise ValueError(f"Limit must be 1 to {MAX_LIMIT}")
        if mode not in MODES:
            raise ValueError(f"Mode must be one of {', '.join(MODES)}")
        rankings = [
            *([self._keyword(query)] if mode != "vector" else []),
            *([self._vector(query)] if mode != "keyword" else []),
        ]
        ranked = sorted(_fuse(rankings).items(), key=lambda item: -item[1])
        return _spread([self._result(row, score) for row, score in ranked])[:limit]

    def get_page(self, name: str) -> StoredPage | None:
        """Find a page by path or bare name, ignoring case, extension and anchor."""
        stem = re.sub(r"\.(html?|md)$", "", name.strip().partition("#")[0], flags=re.I).lower()
        row = self._db.execute(
            "SELECT path, title, category, url, markdown FROM pages "
            "WHERE lower(path) IN (?, ?) OR lower(title) = ? ORDER BY lower(path) = ? DESC LIMIT 1",
            (f"{stem}.htm", f"plugins/{stem}.htm", stem, f"{stem}.htm"),
        ).fetchone()
        return StoredPage(*row) if row else None

    def _keyword(self, query: str) -> list[int]:
        words = re.findall(r"\w+", query.lower())
        terms = [w for w in words if w not in STOPWORDS] or words
        if not terms:
            return []
        rows = self._db.execute(
            f"SELECT rowid FROM chunks_fts WHERE chunks_fts MATCH ? "
            f"ORDER BY bm25(chunks_fts, {FTS_WEIGHTS}) LIMIT ?",
            (" OR ".join(f'"{term}"' for term in terms), CANDIDATES),
        )
        return [row for (row,) in rows]

    def _vector(self, query: str) -> list[int]:
        rows = self._db.execute(
            "SELECT rowid FROM chunks_vec WHERE embedding MATCH ? AND k = ? ORDER BY distance",
            (sqlite_vec.serialize_float32(self._embedder.embed_query(query)), CANDIDATES),
        )
        return [row for (row,) in rows]

    def _result(self, row: int, score: float) -> Result:
        fields = self._db.execute(
            "SELECT page, breadcrumb, url, text FROM chunks WHERE id = ?", (row,)
        ).fetchone()
        return Result(*fields, score=round(score, 4))


def _spread(results: list[Result]) -> list[Result]:
    """Hold back a page's third and later excerpts until other pages have had a turn."""
    seen: Counter[str] = Counter()
    first, held = [], []
    for result in results:
        seen[result.page] += 1
        (first if seen[result.page] <= MAX_PER_PAGE else held).append(result)
    return [*first, *held]


def _fuse(rankings: list[list[int]]) -> dict[int, float]:
    rows = {row for ranking in rankings for row in ranking}
    ranks = [{row: rank for rank, row in enumerate(ranking, 1)} for ranking in rankings]
    return {row: sum(1 / (RRF_K + r[row]) for r in ranks if row in r) for row in rows}
