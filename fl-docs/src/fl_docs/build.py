"""Build the Markdown folder and the SQLite search index."""

import json
import os
import shutil
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import sqlite_vec

from fl_docs.chunk import Chunk, chunk_page, plain_text
from fl_docs.convert import Page, convert_help
from fl_docs.embed import Embedder

MARKER = ".generated-by-fl-docs"
SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE pages (
    path TEXT PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL,
    url TEXT NOT NULL, markdown TEXT NOT NULL
);
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY, page TEXT NOT NULL REFERENCES pages(path),
    breadcrumb TEXT NOT NULL, url TEXT NOT NULL, text TEXT NOT NULL
);
CREATE VIRTUAL TABLE chunks_fts USING fts5(
    title, breadcrumb, keywords, text, tokenize = 'porter unicode61'
);
"""


@dataclass(frozen=True)
class BuildSummary:
    pages: int
    chunks: int
    markdown_dir: Path
    db_path: Path


def build_index(help_dir: Path, data_dir: Path, embedder: Embedder) -> BuildSummary:
    pages = convert_help(help_dir)
    if not pages:
        raise ValueError(f"No help pages found in {help_dir}")
    chunks = _unique([chunk for page in pages for chunk in chunk_page(page)])
    markdown_dir = Path(data_dir) / "markdown"
    db_path = Path(data_dir) / "fl-docs.db"
    write_markdown(pages, markdown_dir)
    write_database(pages, chunks, embedder, db_path, source=str(help_dir))
    return BuildSummary(len(pages), len(chunks), markdown_dir, db_path)


def _unique(chunks: Sequence[Chunk]) -> list[Chunk]:
    """Some pages repeat each other; keep the first copy of identical text."""
    first: dict[tuple[str, str], Chunk] = {}
    for chunk in chunks:
        first.setdefault((chunk.breadcrumb, chunk.text), chunk)
    return list(first.values())


def write_markdown(pages: Sequence[Page], folder: Path) -> None:
    if folder.exists():
        if not (folder / MARKER).exists():
            raise FileExistsError(f"{folder} was not made by fl-docs; move it away first")
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    (folder / MARKER).touch()
    for page in pages:
        file = (folder / page.path).with_suffix(".md")
        file.parent.mkdir(parents=True, exist_ok=True)
        fields = {"title": page.title, "category": page.category, "source": page.url}
        front = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in fields.items())
        file.write_text(f"---\n{front}\n---\n\n{page.markdown}", encoding="utf-8")


def write_database(
    pages: Sequence[Page], chunks: Sequence[Chunk], embedder: Embedder, path: Path, source: str
) -> None:
    """Write to a temporary file, then swap it in, so a failed build keeps the old index."""
    vectors = embedder.embed_documents([chunk.embedding_text for chunk in chunks])
    temporary = path.with_suffix(".tmp")
    temporary.unlink(missing_ok=True)
    with closing(sqlite3.connect(temporary)) as db:
        load_vectors(db)
        db.executescript(SCHEMA)
        db.execute(
            f"CREATE VIRTUAL TABLE chunks_vec USING vec0("
            f"embedding FLOAT[{int(embedder.dim)}] distance_metric=cosine)"
        )
        db.executemany("INSERT INTO meta VALUES (?, ?)", [("model", embedder.name), ("source", source)])
        db.executemany(
            "INSERT INTO pages VALUES (?, ?, ?, ?, ?)",
            [(p.path, p.title, p.category, p.url, p.markdown) for p in pages],
        )
        for row, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True), start=1):
            db.execute(
                "INSERT INTO chunks VALUES (?, ?, ?, ?, ?)",
                (row, chunk.page, chunk.breadcrumb, chunk.url, chunk.text),
            )
            db.execute(
                "INSERT INTO chunks_fts(rowid, title, breadcrumb, keywords, text) VALUES (?, ?, ?, ?, ?)",
                (row, chunk.title, chunk.breadcrumb, chunk.keywords, plain_text(chunk.text)),
            )
            db.execute(
                "INSERT INTO chunks_vec(rowid, embedding) VALUES (?, ?)",
                (row, sqlite_vec.serialize_float32(vector)),
            )
        db.commit()
    os.replace(temporary, path)


def load_vectors(db: sqlite3.Connection) -> None:
    db.enable_load_extension(True)
    sqlite_vec.load(db)
    db.enable_load_extension(False)
