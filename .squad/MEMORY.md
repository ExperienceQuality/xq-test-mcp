# Squad Memory

This file holds canonical, human-readable knowledge for the repository. Update it during memory maintenance when durable conventions, architecture, or decisions are discovered.

## Repository map

- Python STDIO MCP server (`xq-test-mcp`), port of xq-platform `packages/xq-mcp`.
- Package: `src/xq_test_mcp/` — `main.py` (CLI), `server.py`, `discovery.py`, `factory.py`, `tools/*.py` (module-level `provider`).
- Hub scripts: `ci-build`, `ci-test`, `ci-publish` in `pyproject.toml` → `xq_test_mcp.ci`.
- Tests: `tests/` (unit + STDERR e2e + optional wheel-install e2e).

## Conventions

- Python 3.13, **uv**, **ruff** (format/lint), **pyrefly** (typecheck in `ci-build`).
- MCP SDK `mcp==2.4.1`, high-level `MCPServer`, tools via `add_tool(..., structured_output=False)`.
- CLI script: **`xq-mcp`** (not `xq`). Server identity: `xq-test-mcp` / `0.1.0`.
- Tool results: compact JSON text `{instruction, response?}` (parity with TypeScript xq-mcp).

## Architecture

- STDIO only; one stderr line at startup; stdout JSON-RPC only.
- Tool discovery: `pkgutil.iter_modules` over `xq_test_mcp.tools`, skip `_` modules, `provider.provide()`.
- Production deliverable: **wheel** (`uv build` / `ci-publish`) → install → Cursor `command` points at `xq-mcp` on PATH.
- Dev: `uv run xq-mcp`. GitHub hub CI callers deferred until `ExperienceQuality/.github` tag `v2` includes Python workflows.

## Testing strategy

- `uv run pytest -q` — unit (server type, discovery, in-process ping) + STDIO e2e (`.venv/bin/xq-mcp`) + wheel-install e2e after `uv build`.
- `uv run ci-build` — ruff check/format, pyrefly check, compileall.
- `uv run ci-test` — pytest.
- `uv run ci-publish` — `uv build` → `dist/*.whl`.

## Lessons

*Summarize reusable lessons. Detailed structured records go in `.squad/memory/` as NDJSON.*
