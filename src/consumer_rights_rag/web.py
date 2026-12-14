"""Production entry point: the API under /api and the built frontend at /.

The frontend calls /api/... both here and in dev (where Vite proxies it), so one image
serves everything from one origin and needs no CORS.
"""

import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from consumer_rights_rag.main import app as api

FRONTEND_DIST = os.environ.get("FRONTEND_DIST", "frontend/dist")

app = FastAPI(title="Consumer Rights RAG", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/api", api)
# html=True serves index.html for "/"; mounted last so /api wins
app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
