from functools import lru_cache
from typing import Protocol

from fastembed import TextEmbedding
from fastembed.common.model_description import ModelSource, PoolingType

from consumer_rights_rag.models import EMBEDDING_DIM

MODEL_NAME = "intfloat/multilingual-e5-small"


class Embedder(Protocol):
    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedEmbedder:
    """Local embedding model (ADR 0003). Loading it takes seconds, so create it once."""

    def __init__(self) -> None:
        # e5-small is not in fastembed's built-in list, so it is registered here
        TextEmbedding.add_custom_model(
            model=MODEL_NAME,
            pooling=PoolingType.MEAN,
            normalization=True,
            sources=ModelSource(hf=MODEL_NAME),
            dim=EMBEDDING_DIM,
            model_file="onnx/model.onnx",
        )
        self._model = TextEmbedding(model_name=MODEL_NAME)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        # e5 models are trained with a "passage: " prefix on documents and "query: " on questions
        return [vector.tolist() for vector in self._model.embed([f"passage: {t}" for t in texts])]

    def embed_query(self, text: str) -> list[float]:
        vector: list[float] = next(iter(self._model.embed([f"query: {text}"]))).tolist()
        return vector


@lru_cache
def get_embedder() -> Embedder:
    return FastEmbedEmbedder()
