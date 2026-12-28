from datetime import datetime

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# shortcut: preliminary size; must match the embedding model chosen in step 1c (ADR 0003)
EMBEDDING_DIM = 384


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    chunks: Mapped[list["Chunk"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class Chunk(Base):
    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    chunk_index: Mapped[int]
    text: Mapped[str] = mapped_column(Text)
    # None for plain-text files, which have no pages
    page: Mapped[int | None]
    # "2 kap. 10 §"; None for text outside a section and for files uploaded before ADR 0010
    section: Mapped[str | None]
    start_offset: Mapped[int]
    end_offset: Mapped[int]
    embedding: Mapped[list[float]] = mapped_column(VECTOR(EMBEDDING_DIM))

    document: Mapped[Document] = relationship(back_populates="chunks")
