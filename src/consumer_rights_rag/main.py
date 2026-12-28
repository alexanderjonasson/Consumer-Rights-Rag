import logging
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from consumer_rights_rag.config import Settings, get_settings
from consumer_rights_rag.db import get_session
from consumer_rights_rag.embedding import Embedder, get_embedder
from consumer_rights_rag.extraction import UnsupportedFileError
from consumer_rights_rag.generation import (
    NOT_FOUND_ANSWER,
    UNSOURCED_ANSWER,
    AnswerStatus,
    GenerationError,
    GenerationTimeoutError,
    Generator,
    GeneratorNotConfiguredError,
    answer_status,
    get_generator,
)
from consumer_rights_rag.ingestion import NoTextError, ingest_document
from consumer_rights_rag.models import Chunk, Document
from consumer_rights_rag.retrieval import search

app = FastAPI(title="Consumer Rights RAG")


logger = logging.getLogger(__name__)


# Map model failures to clear HTTP errors in one place instead of try/except in each endpoint.
# The upstream error text can hold request ids and API details, so it goes to the log only.
@app.exception_handler(GenerationTimeoutError)
def generation_timeout(_: Request, error: GenerationTimeoutError) -> JSONResponse:
    logger.warning("Model call timed out: %s", error)
    return JSONResponse(status_code=504, content={"detail": "The language model timed out"})


@app.exception_handler(GenerationError)
def generation_failed(_: Request, error: GenerationError) -> JSONResponse:
    logger.error("Model call failed: %s", error)
    return JSONResponse(status_code=502, content={"detail": "The language model could not answer"})


@app.exception_handler(GeneratorNotConfiguredError)
def generator_not_configured(_: Request, error: GeneratorNotConfiguredError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


class DocumentOut(BaseModel):
    id: int
    filename: str
    chunk_count: int


class AskIn(BaseModel):
    # Stripped before the length check, so "   " is rejected instead of costing a model call
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]


class Citation(BaseModel):
    document: str
    chunk_id: int
    page: int | None
    section: str | None
    text: str
    score: float


class AskOut(BaseModel):
    status: AnswerStatus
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

    try:
        document = ingest_document(
            session,
            file.filename or "upload",
            data,
            embedder,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
    except UnsupportedFileError as error:
        raise HTTPException(status_code=415, detail=str(error)) from error
    except NoTextError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return DocumentOut(id=document.id, filename=document.filename, chunk_count=len(document.chunks))


@app.get("/documents")
def list_documents(session: Annotated[Session, Depends(get_session)]) -> list[DocumentOut]:
    rows = session.execute(
        select(Document.id, Document.filename, func.count(Chunk.id))
        .outerjoin(Chunk)
        .group_by(Document.id)
        .order_by(Document.id)
    ).all()
    return [DocumentOut(id=i, filename=name, chunk_count=count) for i, name, count in rows]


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
        return AskOut(status="not_found", answer=NOT_FOUND_ANSWER, citations=[])

    generated = generator.generate(body.question, passages)
    # Keep only ids we actually sent, so the model cannot cite a chunk it never saw
    cited = [p for p in passages if p.chunk_id in generated.cited_chunk_ids]
    status = answer_status(generated.answer, cited)
    if status == "not_found":
        return AskOut(status=status, answer=NOT_FOUND_ANSWER, citations=[])
    if status == "unsourced":  # legal information nobody can check is not shown
        logger.warning("Withheld an answer without a source")
        return AskOut(status=status, answer=UNSOURCED_ANSWER, citations=[])
    return AskOut(
        status=status,
        answer=generated.answer,
        citations=[
            Citation(
                document=p.document,
                chunk_id=p.chunk_id,
                page=p.page,
                section=p.section,
                text=p.text,
                score=p.score,
            )
            for p in cited
        ],
    )
