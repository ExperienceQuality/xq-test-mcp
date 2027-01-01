---
feature: server-skeleton
stage: design
status: in-review
approved_by:
approved_at:
---

# Intent: server-skeleton

## Problem

`xq-test-mcp` only prints a greeting. There is no MCP server, no project structure and no agreed pattern for adding tools, so each new tool would invent its own shape, error handling and context.

## Who is affected

- AI agents running test scenarios: a main agent starts an execution and subagents each run one scenario.
- David, who reviews the code and reads the results.

## Desired outcome

A small, runnable skeleton that fixes the structure and patterns every later tool follows. Agents can start an execution, run a scenario and get a report over MCP stdio, with a fake auth service and no calls to any real system.

### The whole product (context only, not this feature)

The server will let agents perform test steps, verify results, manipulate test data in the database and report. It keeps context as execution > scenario > step, so agents don't manage it.

### Scope of the skeleton

Tools: `start_execution`, `start_scenario`, `end_scenario`, `get_context`, `get_report`.

Flow:

1. The main agent calls `start_execution` and gets an `execution_id`.
2. It gives each subagent that id and a scenario id.
3. The subagent calls `start_scenario(execution_id, scenario_id)` and gets a `context_id`.
4. Every later scenario call sends only `context_id`.
5. The subagent calls `end_scenario`; the main agent calls `get_report`.

### Project structure

```text
src/xq_test_mcp/
  main.py              # main(): read settings, create_server().run()
  server.py            # composition root: create_server(deps) -> MCPServer
  config.py            # settings from environment variables
  tools/               # MCP adapter only; the one place that imports mcp
    envelope.py        # ToolResult and the @enveloped decorator
    lifecycle.py       # register(mcp, services) for the five tools
  services/            # plain Python, no mcp imports
    context.py         # execution, scenario and step rules
    report.py
    outcome.py         # Outcome and Status
  ports/               # typing.Protocol interfaces
    context_store.py
    auth.py
  adapters/            # implementations of the ports
    sqlite_store.py
    fake_auth.py
tests/
  conftest.py          # in-memory MCP client, fakes, temporary database
  unit/                # services and store
  mcp/                 # tool list, input schemas, results, errors
  e2e/                 # one or two stdio tests
```

Later features add `ports/portfolio_api.py` and `ports/portfolio_db.py`, their adapters, and one module in `tools/` and `services/` per tool group.

### Design patterns

| Pattern | Rule |
| --- | --- |
| Ports and adapters | Services depend on `Protocol` interfaces, never on a client library. |
| Composition root | Only `server.py` picks implementations. Tests pass fakes to `create_server`. Importing a module starts nothing. |
| Thin tools | A tool validates input, calls one service and returns the envelope. No business logic. |
| Envelope decorator | One decorator turns an `Outcome` or an exception into `ToolResult`, records the step and masks secrets. Tools don't repeat this. |
| Repository | All persistence goes through `ContextStore`. SQL stays in `sqlite_store.py`. |
| Explicit registration | Each tool module has `register(mcp, services)`, called from `server.py`. No package scanning. |

### Response shape

Every tool returns this, as structured content with a published output schema:

```json
{"scenario_id": "PORTFOLIO-001", "status": "passed", "instruction": "Next, ...", "response": {}}
```

- `passed`: the call did what it should.
- `failed`: a check did not match (a likely product bug).
- `error`: the tool could not run (setup, input or connectivity).
- `scenario_id` is `null` for execution-level calls.
- `instruction` tells the agent what to do next.

### Context and storage

- SQLite file behind `ContextStore`, because subagents may run separate server processes on one machine. Use WAL mode, a busy timeout and short transactions. The path comes from config.
- The server records each call that belongs to a scenario as a step: tool, input, status, response and time. `get_context` reads and is not recorded.
- A scenario's result is its worst step status: `error`, then `failed`, then `passed`.
- The same scenario id in two executions gets two `context_id`s.
- `get_report` returns structured data: the execution, its scenarios, their status and step counts, including scenarios that were never ended.

### Authentication (parked)

A separate service will handle it and will be discussed on its own. Define only the port: get a test user (subject and access token) for a scenario, and renew the token when it expires. The skeleton uses `fake_auth.py`. Tokens never appear in tool results, step records, reports or logs.

### Done when

- `uv run xq-mcp` starts a stdio server that lists the five tools.
- An in-memory test runs the whole flow and checks the report.
- Two scenarios in one execution do not see each other's context, including through two server instances on one database file.
- An unknown `execution_id` or `context_id` returns `status: error` in the envelope.
- One stdio test shows the process starts and stdout carries only protocol messages.
- `uv run ruff check`, `uv run ruff format --check`, `uv run pyrefly check` and `uv run pytest` pass.
- A `.gitignore` exists and the committed `__pycache__` files are removed.
- `.squad/MEMORY.md` and `README.md` describe what was built.

## Constraints

- Python 3.13, `uv`, `src/` layout, `uv_build`.
- Official SDK, pinned as `mcp==2.4.1`. Use `from mcp.server import MCPServer`; `FastMCP` imports are for SDK v1 and no longer work.
- Transport is stdio only. Log with `logging` to stderr; never `print()`.
- The command is `xq-mcp` (`.squad/MEMORY.md`), replacing the `xq` script in `pyproject.toml`.
- Test dependencies: `pytest`, `ruff`, `pyrefly`. The SDK brings the `anyio` pytest plugin.
- Everything runs on one machine.
- Out of scope: portfolio API calls, database test data, verification tools, real authentication, and mock servers (WireMock and its client are built separately).

### Verified SDK behavior (`mcp` 2.4.1)

- A decorator using `functools.wraps` keeps the tool's input schema and output schema.
- A decorator that catches exceptions and returns `ToolResult` keeps the envelope. Without it, the caller gets a plain error with no structured content.
- Arguments that fail the input schema are rejected before the function runs, so that one case does not use the envelope. Accept it, and check ids inside the service instead of with schema patterns.
- A failing tool does not raise in an in-memory test. Assert on the result.

### Where this differs from `.squad/MEMORY.md`

The notes plan a port of the TypeScript `xq-mcp` with text-only results (`structured_output=False`, `{instruction, response?}`), tool discovery by package scanning and an in-process ping test. This intent uses structured results with `scenario_id` and `status`, explicit registration and `list_tools()` in tests (`ping` is not available on the protocol version the test client selects).

## Open questions

- Does this replace the planned port of the TypeScript `xq-mcp`, or must some of its tools come across later?
- Should test users be deleted after a run? (Belongs to the parked authentication discussion.)
