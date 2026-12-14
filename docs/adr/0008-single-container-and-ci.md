# 0008: One container for API and frontend, and a CI with no paid calls

**Status.** Accepted (2026-12-14).

**Context.** The app should start with one command, look the same in dev and production, and be checked on every push without spending API credit.

**Decision.** A two-stage Dockerfile builds the React app with Node, then copies the static files into a slim Python image. `web.py` mounts the API under `/api` and the frontend at `/`, so the browser talks to one origin; in dev, Vite proxies `/api` the same way. The embedding model is downloaded during the build, and migrations run on every start (they are idempotent). The image runs as a non-root user. CI has three jobs: Python checks and tests against a pgvector service container plus the retrieval eval with a hit@5 floor of 0.70; frontend lint, build and Playwright with a mocked API; and `docker compose up --build` with a health check.

**Alternatives.** Separate frontend container behind Nginx (one more service for static files). CORS between two origins (more config, and a source of dev/prod differences). Running the paid answer eval in CI (costs money on every push, and needs a secret).

**Consequences.** One `docker compose up` runs everything. The image is 1.8 GB: about 0.6 GB of Python dependencies and the 0.47 GB model (measured with `docker history`). Creating the user before the model download avoids a `chown -R` layer that copied the model a second time (2.58 GB before). Builds are slow, but the model loads in about 2 s at runtime. CI catches retrieval regressions for free; answer quality is still measured by hand with `--generate`.
