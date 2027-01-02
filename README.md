# xq-test-mcp

MCP server for agents that run test scenarios. This is the skeleton: it keeps
context as execution, scenario and step, and reports results. It calls no real
system, and authentication is faked.

## Run

```bash
uv sync
uv run xq-mcp
```

The server speaks MCP over stdio. Logs go to stderr.

| Variable | Meaning | Default |
| --- | --- | --- |
| `XQ_MCP_DB` | SQLite file shared by all server processes | `~/.xq-test-mcp/context.db` |

## Tools

| Tool | Input | Called by |
| --- | --- | --- |
| `start_execution` | none | main agent |
| `start_scenario` | `execution_id`, `scenario_id` | subagent |
| `get_context` | `context_id` | subagent |
| `end_scenario` | `context_id` | subagent |
| `get_report` | `execution_id` | main agent |

Every tool returns `{scenario_id, status, instruction, response}`. `status` is
`passed`, `failed` or `error`. A scenario's result is its worst step status.
Arguments that do not match the input schema are rejected by the MCP SDK and do
not use this shape.

## Layout

`tools/` calls `services/`, `services/` depends on the interfaces in `ports/`,
`adapters/` implements them, and only `server.py` chooses the implementations.
Only `tools/` and `server.py` import `mcp`.

To add a tool group: add a service in `services/`, a module in `tools/` with
`register(mcp, ...)`, and call it from `server.py`.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for the code layout and how to add a tool.

## Check

```bash
uv run pytest
uv run ruff check && uv run ruff format --check && uv run pyrefly check
```
