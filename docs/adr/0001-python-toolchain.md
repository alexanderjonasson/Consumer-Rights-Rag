# 0001: Python toolchain — uv, ruff, mypy, pytest

**Context.** First Python project for the author; needs reproducible installs, linting, type checks and tests that run the same locally and in CI.

**Decision.** uv for Python version, virtualenv and lockfile (`uv.lock`); ruff for lint and import sorting; mypy in strict mode; pytest. Code lives in a `src/` layout so tests import the installed package, not loose files.

**Alternatives.** pip + venv (no lockfile, more manual steps); Poetry (slower, separate Python management); pyright instead of mypy (faster, but mypy is the more common default in Python teams and plugs into Pydantic).

**Consequences.** One tool (`uv sync`, `uv run ...`) covers setup in CI and Docker. Strict mypy means every function needs type hints, which costs some speed but catches errors early, similar to `strict` in TypeScript.
