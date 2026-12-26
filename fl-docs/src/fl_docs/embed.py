"""Local text embeddings."""

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from fl_docs.config import DEFAULT_MODEL, MODEL_CACHE_DIR


QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


def query_prefix(model: str) -> str:
    """These model families expect an instruction on queries, which fastembed does not add."""
    is_trained_with_it = model.startswith(("BAAI/bge-", "snowflake/")) and "-zh" not in model
    return QUERY_INSTRUCTION if is_trained_with_it else ""


class Embedder(Protocol):
    name: str
    dim: int

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class LocalEmbedder:
    """Runs an ONNX model on the CPU. The model downloads once, then works offline."""

    def __init__(self, name: str = DEFAULT_MODEL, cache_dir: Path = MODEL_CACHE_DIR) -> None:
        from fastembed import TextEmbedding  # slow import, so only when needed

        self.name = name
        self._model = TextEmbedding(name, cache_dir=str(cache_dir))
        self.dim = self._model.embedding_size

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self._model.passage_embed(texts, batch_size=32)]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self._model.query_embed(query_prefix(self.name) + text))).tolist()
