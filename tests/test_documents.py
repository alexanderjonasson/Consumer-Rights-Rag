from io import BytesIO

from conftest import FakeEmbedder
from fastapi.testclient import TestClient
from httpx2 import Response
from reportlab.pdfgen import canvas
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from consumer_rights_rag.config import Settings
from consumer_rights_rag.models import EMBEDDING_DIM, Chunk, Document

LAW_TEXT = "1 § Denna lag gäller köp av varor som en näringsidkare säljer till en konsument. " * 3


def make_pdf(pages: list[str]) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    for page_text in pages:
        pdf.drawString(72, 720, page_text)
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def upload(client: TestClient, filename: str, data: bytes) -> Response:
    return client.post("/documents", files={"file": (filename, data)})


def document_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Document)) or 0


def test_upload_text_file_stores_chunks_with_offsets(
    client: TestClient, db_session: Session, fake_embedder: FakeEmbedder
) -> None:
    response = upload(client, "konsumentkoplagen.txt", LAW_TEXT.encode())

    assert response.status_code == 201
    body = response.json()
    chunks = db_session.scalars(
        select(Chunk).where(Chunk.document_id == body["id"]).order_by(Chunk.chunk_index)
    ).all()
    assert body["chunk_count"] == len(chunks) > 1
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    for chunk in chunks:
        assert LAW_TEXT[chunk.start_offset : chunk.end_offset] == chunk.text
        assert chunk.page is None
        assert chunk.section is not None
        assert len(chunk.embedding) == EMBEDDING_DIM
    assert fake_embedder.calls == [[c.text for c in chunks]]


def test_upload_pdf_keeps_page_numbers(client: TestClient, db_session: Session) -> None:
    pdf = make_pdf(["Forsta sidan handlar om angerratt.", "Andra sidan handlar om reklamation."])

    response = upload(client, "lag.pdf", pdf)

    assert response.status_code == 201
    assert set(db_session.scalars(select(Chunk.page)).all()) == {1, 2}


def test_rejects_unsupported_file_type(client: TestClient, db_session: Session) -> None:
    response = upload(client, "lag.docx", b"anything")

    assert response.status_code == 415
    assert document_count(db_session) == 0


def test_rejects_text_that_is_not_utf8(client: TestClient) -> None:
    response = upload(client, "lag.txt", "Ångerrätt".encode("latin-1"))

    assert response.status_code == 415


def test_rejects_broken_pdf(client: TestClient) -> None:
    response = upload(client, "lag.pdf", b"this is not a pdf")

    assert response.status_code == 415


def test_rejects_file_without_text(client: TestClient, db_session: Session) -> None:
    response = upload(client, "tom.txt", b"   \n  ")

    assert response.status_code == 422
    assert document_count(db_session) == 0


def test_rejects_too_large_file(client: TestClient, settings: Settings) -> None:
    settings.max_upload_bytes = 10

    response = upload(client, "lag.txt", b"x" * 11)

    assert response.status_code == 413


def test_list_documents_returns_uploads_with_chunk_counts(client: TestClient) -> None:
    assert client.get("/documents").json() == []
    client.post("/documents", files={"file": ("a.txt", b"x" * 120, "text/plain")})

    assert client.get("/documents").json() == [{"id": 1, "filename": "a.txt", "chunk_count": 3}]
