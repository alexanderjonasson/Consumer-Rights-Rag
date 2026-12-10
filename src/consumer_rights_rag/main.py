from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from consumer_rights_rag.chunking import chunk_text
from consumer_rights_rag.config import Settings, get_settings
from consumer_rights_rag.db import get_session
from consumer_rights_rag.embedding import Embedder, get_embedder
from consumer_rights_rag.extraction import UnsupportedFileError, extract_pages
from consumer_rights_rag.models import Chunk, Document

app = FastAPI(title="Consumer Rights RAG")


class DocumentOut(BaseModel):
    id: int
    filename: str
    chunk_count: int


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Plain `def`, not `async def`: PDF parsing and embedding are CPU work, so FastAPI
# runs this in a thread pool instead of blocking the event loop.
@app.post("/documents", status_code=201)
def upload_document(
    file: UploadFile,
    session: Annotated[Session, Depends(get_session)],
    embedder: Annotated[Embedder, Depends(get_embedder)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DocumentOut:
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File is too large")

    filename = file.filename or "upload"
    try:
        pages = extract_pages(filename, data)
    except UnsupportedFileError as error:
        raise HTTPException(status_code=415, detail=str(error)) from error

    text_chunks = [
        chunk
        for page_number, page_text in pages
        for chunk in chunk_text(
            page_text, size=settings.chunk_size, overlap=settings.chunk_overlap, page=page_number
        )
    ]
    if not text_chunks:
        raise HTTPException(
            status_code=422, detail="No extractable text (scanned PDFs are not supported)"
        )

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
    return DocumentOut(id=document.id, filename=document.filename, chunk_count=len(text_chunks))
