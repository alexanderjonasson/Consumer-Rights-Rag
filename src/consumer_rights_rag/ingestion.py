from sqlalchemy.orm import Session

from consumer_rights_rag.chunking import chunk_by_section, chunk_text
from consumer_rights_rag.embedding import Embedder
from consumer_rights_rag.extraction import extract_pages
from consumer_rights_rag.models import Chunk, Document


class NoTextError(ValueError):
    """The file was readable but held no text (for example a scanned PDF)."""


def ingest_document(
    session: Session,
    filename: str,
    data: bytes,
    embedder: Embedder,
    *,
    chunk_size: int,
    chunk_overlap: int,
    by_section: bool = False,
) -> Document:
    """Extract, chunk, embed and store one file. Raises UnsupportedFileError or NoTextError."""
    chunker = chunk_by_section if by_section else None
    text_chunks = [
        chunk
        for page_number, page_text in extract_pages(filename, data)
        for chunk in (
            chunker(page_text, max_size=chunk_size, overlap=chunk_overlap, page=page_number)
            if chunker
            else chunk_text(page_text, size=chunk_size, overlap=chunk_overlap, page=page_number)
        )
    ]
    if not text_chunks:
        raise NoTextError("No extractable text (scanned PDFs are not supported)")

    vectors = embedder.embed_passages([chunk.text for chunk in text_chunks])
    document = Document(
        filename=filename,
        chunks=[
            Chunk(
                chunk_index=index,
                text=chunk.text,
                page=chunk.page,
                start_offset=chunk.start_offset,
                end_offset=chunk.end_offset,
                embedding=vector,
            )
            for index, (chunk, vector) in enumerate(zip(text_chunks, vectors, strict=True))
        ],
    )
    session.add(document)
    session.commit()
    return document
