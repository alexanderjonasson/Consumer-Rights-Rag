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
    by_section: bool = True,
) -> Document:
    """Extract, chunk, embed and store one file. Raises UnsupportedFileError or NoTextError."""
    pages = extract_pages(filename, data)
    if by_section:
        text_chunks = chunk_by_section(pages, max_size=chunk_size, overlap=chunk_overlap)
    else:  # only the evaluation, to compare
        text_chunks = [
            chunk
            for page, text in pages
            for chunk in chunk_text(text, size=chunk_size, overlap=chunk_overlap, page=page)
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
                section=chunk.section,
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
