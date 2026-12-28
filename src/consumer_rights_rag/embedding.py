from functools import lru_cache
from typing import Protocol

from fastembed import TextEmbedding

MODEL_NAME = "intfloat/multilingual-e5-large"
# fastembed takes 256 texts at a time by default, which needs far too much memory for this model
BATCH_SIZE = 4


class Embedder(Protocol):
    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedEmbedder:
    """Local embedding model (ADR 0011). Loading it takes seconds, so create it once."""

    def __init__(self) -> None:
        self._model = TextEmbedding(model_name=MODEL_NAME)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        # e5 models are trained with a "passage: " prefix on documents and "query: " on questions
        passages = [f"passage: {t}" for t in texts]
        return [v.tolist() for v in self._model.embed(passages, batch_size=BATCH_SIZE)]

    def embed_query(self, text: str) -> list[float]:
        vector: list[float] = next(iter(self._model.embed([f"query: {text}"]))).tolist()
        return vector


@lru_cache
def get_embedder() -> Embedder:
    return FastEmbedEmbedder()
