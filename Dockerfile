# Stage 1: build the React frontend to static files
FROM node:24-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: the Python app, which also serves the built frontend
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    FASTEMBED_CACHE_PATH=/app/.fastembed \
    PATH=/app/.venv/bin:$PATH

# Dependencies first, so code changes don't reinstall them
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev

# Create the user before the model download: a later chown -R would copy the
# whole model into a new layer and double the image size
RUN useradd --create-home app && mkdir /app/.fastembed && chown app /app/.fastembed
USER app

# Bake the embedding model into the image so the first request doesn't download it
RUN python -c "from consumer_rights_rag.embedding import FastEmbedEmbedder; FastEmbedEmbedder()"

COPY alembic.ini ./
COPY migrations ./migrations
COPY --from=frontend /app/frontend/dist ./frontend/dist
EXPOSE 8000
# Migrations are idempotent, so running them on every start keeps the schema current
CMD ["sh", "-c", "alembic upgrade head && uvicorn consumer_rights_rag.web:app --host 0.0.0.0 --port 8000"]
