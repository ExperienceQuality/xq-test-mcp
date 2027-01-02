---
feature: server-skeleton
stage: plan
status: in-review
approved_by:
approved_at:
---

# Plan: server-skeleton

## Ordered steps

1. [x] Project setup: `mcp<2`, development dependencies, `xq-mcp` script, Ruff exclusions.
2. [x] Domain types and ports.
3. [x] SQLite store and settings, tests first.
4. [x] Fake auth and services, tests first.
5. [x] Envelope and one tool, confirming the SDK v1 points in the spec.
6. [x] Remaining tools, server and entry point, tests first.
7. [x] stdio test and `README.md`.

## Files to change

| Step | Files |
| --- | --- |
| 1 | `pyproject.toml`, `uv.lock` |
| 2 | `src/xq_test_mcp/services/outcome.py`, `ports/auth.py`, `ports/context_store.py` |
| 3 | `adapters/sqlite_store.py`, `config.py`, `tests/unit/test_sqlite_store.py` |
| 4 | `adapters/fake_auth.py`, `services/context.py`, `services/report.py`, `tests/unit/test_services.py` |
| 5, 6 | `tools/envelope.py`, `tools/lifecycle.py`, `server.py`, `main.py`, `tests/conftest.py`, `tests/mcp/test_tools.py` |
| 7 | `tests/e2e/test_stdio.py`, `README.md` |

## Verification

| Step | Check |
| --- | --- |
| 1 | `uv sync`, `uv run xq-mcp`, `uv run ruff check` |
| 2 | `uv run pyrefly check` |
| 3, 4 | `uv run pytest tests/unit`, seen failing before the code exists |
| 5, 6 | `uv run pytest tests/mcp` |
| 7 | `uv build`, `uv run ruff check && uv run ruff format --check && uv run pyrefly check`, `uv run pytest` |

The spec also names `.squad/MEMORY.md`. That file is no longer in the repository, so only `README.md` is updated.
