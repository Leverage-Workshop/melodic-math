"""Measure how often search finds the right manual page for known questions."""

import json
from dataclasses import dataclass
from pathlib import Path

from fl_docs.search import SearchIndex

DEPTH = 10


@dataclass(frozen=True)
class Question:
    query: str
    pages: tuple[str, ...]


@dataclass(frozen=True)
class Report:
    mode: str
    hit_at_1: float
    hit_at_5: float
    mrr: float
    missed: tuple[str, ...]


def load_questions(path: Path) -> list[Question]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Question(row["query"], tuple(row["pages"])) for row in rows]


def evaluate(index: SearchIndex, questions: list[Question], mode: str) -> Report:
    if not questions:
        raise ValueError("No questions to evaluate")
    unknown = [p for q in questions for p in q.pages if index.get_page(p) is None]
    if unknown:
        raise ValueError(f"Pages not in the index: {', '.join(unknown)}")
    ranks = [_rank(index, question, mode) for question in questions]
    total = len(questions)
    return Report(
        mode=mode,
        hit_at_1=sum(rank == 1 for rank in ranks) / total,
        hit_at_5=sum(0 < rank <= 5 for rank in ranks) / total,
        mrr=sum(1 / rank for rank in ranks if rank) / total,
        missed=tuple(q.query for q, rank in zip(questions, ranks) if not 0 < rank <= 5),
    )


def _rank(index: SearchIndex, question: Question, mode: str) -> int:
    """Position of the first right page, or 0 when it is not in the top results."""
    results = index.search(question.query, limit=DEPTH, mode=mode)
    return next((i for i, r in enumerate(results, 1) if r.page in question.pages), 0)
