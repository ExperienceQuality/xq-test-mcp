---
feature: server-skeleton
stage: design
status: approved
approved_by: chauhaidang
approved_at: 2027-01-01
---

# Spec: server-skeleton

## How to use this spec

David writes the code and the tests. Agents do not create or edit files under `src/` or `tests/`, or `pyproject.toml`, unless David asks for that specific change. They may explain, review and run checks when asked.

Work through the slices in order. Each one ends with something you can run. Signatures below fix the boundaries between files; the bodies are yours, and you can change a signature if it reads badly once written.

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
10. Python 3.13, `mcp==2.4.1`; `pytest`, `ruff`, `pyrefly` as development dependencies.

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

### Slice 1: project setup

- `pyproject.toml`: add `mcp==2.4.1`, a `dev` dependency group, and replace the `xq` script with `xq-mcp`.
- `main.py`: rename or keep `run()`, and point the script at it.
- Done: `uv sync` and `uv run ruff check` work.

### Slice 2: domain types and ports

```python
# services/outcome.py
class Status(StrEnum): PASSED, FAILED, ERROR

@dataclass(frozen=True)
class Outcome:
    status: Status
    instruction: str
    response: dict[str, Any]
    scenario_id: str | None = None

# ports/auth.py
@dataclass(frozen=True)
class TestUser:
    subject: str
    access_token: str          # keep out of repr

class AuthService(Protocol):
    def get_user(self, scenario_id: str) -> TestUser: ...
    def renew(self, user: TestUser) -> TestUser: ...

# ports/context_store.py
class ContextStore(Protocol):
    def create_execution(self) -> str: ...
    def execution_exists(self, execution_id: str) -> bool: ...
    def create_scenario(self, execution_id: str, scenario_id: str, subject: str) -> str: ...
    def get_scenario(self, context_id: str) -> Scenario | None: ...
    def end_scenario(self, context_id: str) -> None: ...
    def add_step(self, context_id: str, step: Step) -> None: ...
    def list_steps(self, context_id: str) -> list[Step]: ...
    def list_scenarios(self, execution_id: str) -> list[Scenario]: ...
```

You define `Scenario` and `Step` as frozen dataclasses next to the port.

- Done: `uv run pyrefly check` passes.

### Slice 3: SQLite store

- `adapters/sqlite_store.py` implements `ContextStore`; the constructor takes the database path.
- `config.py` reads the path from `XQ_MCP_DB`, with a default you choose.
- Open a short-lived connection per operation, so no connection is shared across threads or processes.
- Tests in `tests/unit/`: round trip for each method; two store instances on one temporary file see each other's writes.

### Slice 4: services

- `services/context.py`: `start_execution`, `start_scenario`, `end_scenario`, `get_context`, each returning an `Outcome`.
- `services/report.py`: `get_report`, including scenarios never ended.
- `adapters/fake_auth.py`: predictable subject and a fake token.
- Tests in `tests/unit/`: the full flow, unknown ids, worst-status ordering, isolation between two scenarios.

### Slice 5: tools and server

- `tools/envelope.py`: the `ToolResult` pydantic model and `@enveloped`. It turns an `Outcome` or an exception into `ToolResult`, records the step and masks secrets. Use `functools.wraps` so the tool keeps its schemas.
- `tools/lifecycle.py`: `register(mcp, services)` with five thin tools.
- `server.py`: `create_server(deps) -> MCPServer`.
- `main.py`: read settings, configure logging to stderr, build the server, `run()` (stdio is the default).
- The decorator must know the `context_id` to record a step, including for `start_scenario`, where it exists only in the result. Decide how it gets it; this is the one real design puzzle here.
- Tests in `tests/mcp/`, using `async with Client(create_server(fakes)) as client:`: tool names, input and output schemas, full flow, unknown ids, no token anywhere in results or stored steps.

### Slice 6: stdio test and documents

- `tests/e2e/`: launch the server with `Client(StdioServerParameters(...))` (import from `mcp.client.stdio`) and list the tools.
- Update `README.md` and `.squad/MEMORY.md`.

### Choices made in this spec

These were not in the intent. Change any you disagree with before approving.

- A second `start_scenario` for the same execution and scenario creates a new `context_id`.
- `end_scenario` on an ended scenario returns `error` and records nothing, so a passed scenario is not turned into an error.
- A scenario that was never ended reports its current worst status with `ended: false`.
- The database path variable is `XQ_MCP_DB`.
- `failed` is defined and tested in the services, though no tool in the skeleton produces it.

### References

- SDK at the pinned version: [README](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/README.md), [server.py](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/server/mcpserver/server.py), [client.py](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/client/client.py), [stdio.py](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/client/stdio.py).
- The envelope behaviour with `functools.wraps` and caught exceptions is recorded in `intent.md` as verified. It was not re-run for this spec. Check it with your first test in slice 5.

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
- Agents implementing the feature.
