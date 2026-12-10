from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from consumer_rights_rag.chunking import chunk_text
from consumer_rights_rag.config import Settings, get_settings
from consumer_rights_rag.db import get_session
from consumer_rights_rag.embedding import Embedder, get_embedder
from consumer_rights_rag.extraction import UnsupportedFileError, extract_pages
from consumer_rights_rag.generation import (
    NOT_FOUND_ANSWER,
    GenerationError,
    GenerationTimeoutError,
    Generator,
    GeneratorNotConfiguredError,
    get_generator,
)
from consumer_rights_rag.models import Chunk, Document
from consumer_rights_rag.retrieval import search

app = FastAPI(title="Consumer Rights RAG")


# Map model failures to clear HTTP errors in one place instead of try/except in each endpoint
@app.exception_handler(GenerationTimeoutError)
def generation_timeout(_: Request, error: GenerationTimeoutError) -> JSONResponse:
    return JSONResponse(status_code=504, content={"detail": str(error)})


@app.exception_handler(GenerationError)
def generation_failed(_: Request, error: GenerationError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(error)})


@app.exception_handler(GeneratorNotConfiguredError)
def generator_not_configured(_: Request, error: GeneratorNotConfiguredError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


class DocumentOut(BaseModel):
    id: int
    filename: str
    chunk_count: int


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class Citation(BaseModel):
    document: str
    chunk_id: int
    page: int | None
    text: str
    score: float


class AskOut(BaseModel):
    answer: str
    citations: list[Citation]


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


@app.post("/ask")
def ask(
    body: AskIn,
    session: Annotated[Session, Depends(get_session)],
    embedder: Annotated[Embedder, Depends(get_embedder)],
    generator: Annotated[Generator, Depends(get_generator)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AskOut:
    passages = search(session, embedder.embed_query(body.question), k=settings.top_k)
    if not passages:  # nothing uploaded yet: no need to pay for a model call
        return AskOut(answer=NOT_FOUND_ANSWER, citations=[])

    generated = generator.generate(body.question, passages)
    # Keep only ids we actually sent, so the model cannot cite a chunk it never saw
    cited = set(generated.cited_chunk_ids)
    return AskOut(
        answer=generated.answer,
        citations=[
            Citation(
                document=p.document, chunk_id=p.chunk_id, page=p.page, text=p.text, score=p.score
            )
            for p in passages
            if p.chunk_id in cited
        ],
    )
