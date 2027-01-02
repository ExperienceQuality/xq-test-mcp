---
feature: server-skeleton
stage: design
status: approved
approved_by: chauhaidang
approved_at: 2027-01-02
---

# Spec: server-skeleton

## Who builds

An agent implements and tests this feature so David can watch how it develops and tests (2027-01-02). David approves this spec before planning and reviews the result. The agent does not push or open a pull request unless David asks.

## Requirements

1. `uv run xq-mcp` starts a stdio MCP server exposing exactly `start_execution`, `start_scenario`, `end_scenario`, `get_context`, `get_report`.
2. Every tool returns `{scenario_id, status, instruction, response}` as structured content with an output schema.
3. `status` is `passed`, `failed` or `error`. `scenario_id` is `null` for execution-level calls.
4. Unknown `execution_id` or `context_id` gives `status: error` in that envelope, not a bare exception.
5. State lives in SQLite (WAL, busy timeout, short transactions) and is shared by server processes on one database file.
6. Each call that belongs to a scenario is recorded as a step (tool, input, status, response, time). `get_context` is not recorded.
7. A scenario's result is its worst step status: `error`, then `failed`, then `passed`.
8. Authentication is a port with a fake adapter. Tokens never appear in results, steps, reports or logs.
9. Logging goes to stderr with `logging`. No `print()`.
10. Python 3.13, SDK v1 as `mcp<2` (1.30.0 expected) with `FastMCP`; `pytest`, `ruff`, `pyrefly` as development dependencies.

## Design

Layout and patterns are in `intent.md`. Dependency direction: `tools` calls `services`, `services` calls `ports`, `adapters` implement `ports`, and only `server.py` knows the adapters. Only `tools/` and `server.py` import `mcp`.

### Tool contracts

| Tool | Input | `response` on success |
| --- | --- | --- |
| `start_execution` | none | `{execution_id}` |
| `start_scenario` | `execution_id`, `scenario_id` | `{context_id}` |
| `end_scenario` | `context_id` | `{result, step_count}` |
| `get_context` | `context_id` | `{execution_id, scenario_id, subject, ended, step_count}` |
| `get_report` | `execution_id` | `{execution_id, scenarios: [{scenario_id, context_id, result, step_count, ended}]}` |

### Slices, built and tested in this order

1. **Project setup.** `uv add "mcp<2"`; development dependencies; `xq-mcp` replaces the `xq` script; Ruff excludes `.claude`, `.squad` and `intent`, which are not product code.
2. **Domain types and ports.** `services/outcome.py` (`Status`, `Outcome`), `ports/auth.py` (`TestUser`, `AuthService`), `ports/context_store.py` (`Scenario`, `Step`, `ContextStore`).
3. **SQLite store.** `adapters/sqlite_store.py`, one short-lived connection per operation; `config.py` reads `XQ_MCP_DB`.
4. **Services.** `services/context.py`, `services/report.py`, `adapters/fake_auth.py`.
5. **Tools and server.** `tools/envelope.py` (`ToolResult`, `@enveloped`), `tools/lifecycle.py` (`register`), `server.py` (`create_server(deps) -> FastMCP`), `main.py`. `Outcome` carries the `context_id` used to record a step, which is not copied into `ToolResult`.
6. **stdio test and documents.** One test over a real subprocess; update `README.md` and `.squad/MEMORY.md`.

Each slice writes its tests first, runs them to see them fail, then implements.

### SDK v1 points

- Imports: `from mcp.server.fastmcp import FastMCP`. `run()` defaults to stdio.
- A `BaseModel` return type gives the output schema and structured content.
- In-memory tests use `mcp.shared.memory.create_connected_server_and_client_session`. The stdio test uses `ClientSession` with `mcp.client.stdio.stdio_client`.
- Protocol fields are camelCase (`inputSchema`, `outputSchema`, `structuredContent`, `isError`).

To be confirmed by the first tests of slice 5, before the other tools are written:

- A `functools.wraps` decorator keeps the input and output schemas.
- A decorator that catches exceptions and returns `ToolResult` keeps the envelope.
- Arguments that fail the input schema are rejected before the function runs. That case does not use the envelope, so ids are checked in the service, not with schema patterns.
- A failing tool does not raise in the in-memory client.

If one of these is false, stop and bring the spec back to David.

### Choices made in this spec

- A second `start_scenario` for the same execution and scenario creates a new `context_id`.
- `end_scenario` on an ended scenario returns `error` and records nothing.
- A scenario that was never ended reports its current worst status with `ended: false`.
- The database path variable is `XQ_MCP_DB`.
- `failed` is defined and tested in the services, though no tool in the skeleton produces it.

### References

SDK source at v1.30.0: [server.py](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/server/fastmcp/server.py), [func_metadata.py](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/server/fastmcp/utilities/func_metadata.py), [memory.py](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/shared/memory.py), [stdio client](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/client/stdio/__init__.py).

## Acceptance criteria

- [ ] `uv run xq-mcp` starts a stdio server listing the five tools.
- [ ] An in-memory test runs the whole flow and checks the report.
- [ ] Two scenarios in one execution do not see each other's context, including through two server instances on one database file.
- [ ] Unknown `execution_id` or `context_id` returns `status: error` in the envelope.
- [ ] No token appears in results, stored steps, reports or logs.
- [ ] One stdio test shows the process starts and stdout carries only protocol messages.
- [ ] `uv run ruff check`, `uv run ruff format --check`, `uv run pyrefly check` and `uv run pytest` pass.
- [ ] `README.md` and `.squad/MEMORY.md` describe what was built.

## Out of scope

- Portfolio API calls, database test data and verification tools.
- Real authentication and test-user cleanup.
- Mock servers.
- Anything ported from the TypeScript `xq-mcp`.
