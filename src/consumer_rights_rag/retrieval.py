from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from consumer_rights_rag.models import Chunk, Document


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: int
    document: str
    page: int | None
    text: str
    score: float  # cosine similarity, higher is closer


def search(session: Session, query_embedding: list[float], *, k: int) -> list[RetrievedChunk]:
    """Return the k chunks closest to the query, closest first."""
    # shortcut: exact scan of every row, fine for a few thousand chunks; add an HNSW index
    # (ADR 0002) when the table grows.
    distance = Chunk.embedding.cosine_distance(query_embedding)
    rows = session.execute(
        select(Chunk.id, Document.filename, Chunk.page, Chunk.text, distance)
        .join(Document)
        .order_by(distance)
        .limit(k)
    ).all()
    return [
        RetrievedChunk(chunk_id=row[0], document=row[1], page=row[2], text=row[3], score=1 - row[4])
        for row in rows
    ]
