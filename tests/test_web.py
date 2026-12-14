import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def test_serves_frontend_at_root_and_api_under_api(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "index.html").write_text("<h1>frontend</h1>", encoding="utf-8")
    monkeypatch.setenv("FRONTEND_DIST", str(tmp_path))
    import consumer_rights_rag.web as web

    client = TestClient(importlib.reload(web).app)

    assert "frontend" in client.get("/").text
    assert client.get("/api/health").json() == {"status": "ok"}
