# Contributing to xq-test-mcp

## Set up

You need [uv](https://docs.astral.sh/uv/). The Python version is in `.python-version`.

```bash
uv sync
uv run pytest
```

## Try the server

`uv run xq-mcp` waits for an MCP client on stdin. To use it from Claude Code,
replace the path with your checkout:

```bash
claude mcp add xq-test -- uv --directory /path/to/xq-test-mcp run xq-mcp
```

To call tools by hand, use the
[MCP Inspector](https://github.com/modelcontextprotocol/inspector), which needs
Node.js:

```bash
npx @modelcontextprotocol/inspector uv run xq-mcp
```

Set `XQ_MCP_DB` to a temporary file to keep experiments out of
`~/.xq-test-mcp/context.db`.

## How the code is organised

All paths are under `src/xq_test_mcp/`.

| Path | What it does | May import |
| --- | --- | --- |
| `tools/` | Publishes MCP tools and shapes every response | `services`, `mcp` |
| `services/` | The rules. Plain Python | `ports` |
| `ports/` | Interfaces (`Protocol`) and the data they pass | nothing from this package |
| `adapters/` | Implementations of the ports: SQLite, fake auth | `ports` |
| `server.py` | Chooses the adapters and wires everything | all of the above |
| `main.py` | The `xq-mcp` command: logging and startup | `server`, `config` |

One call, for example `end_scenario`:

1. The MCP SDK checks the arguments against the tool's input schema.
2. `tools/lifecycle.py` receives the call.
3. `respond` in `tools/envelope.py` runs the work.
4. `ContextService.end_scenario` applies the rules, using the store.
5. `respond` hides secrets, records the step and returns a `ToolResult`.

## Add a tool

This example adds `list_steps`, which returns the tool names recorded for a
scenario.

1. Write a failing test in `tests/mcp/test_tools.py`:

   ```python
   async def test_list_steps(client):
       execution = await call(client, "start_execution")
       started = await call(
           client,
           "start_scenario",
           execution_id=execution["response"]["execution_id"],
           scenario_id="S-1",
       )
       context_id = started["response"]["context_id"]

       result = await call(client, "list_steps", context_id=context_id)

       assert result["response"] == {"tools": ["start_scenario"]}
   ```

2. Add the rule to `ContextService` in `services/context.py`:

   ```python
   def list_steps(self, context_id: str) -> Outcome:
       scenario = self._store.get_scenario(context_id)
       if scenario is None:
           return _unknown_context()
       tools = [step.tool for step in self._store.list_steps(context_id)]
       return Outcome(
           Status.PASSED,
           "Next, continue the scenario or call end_scenario.",
           {"tools": tools},
           scenario.scenario_id,
       )
   ```

3. Publish it inside `register` in `tools/lifecycle.py`:

   ```python
   @mcp.tool()
   def list_steps(context_id: str) -> ToolResult:
       """List the tools recorded for a scenario."""
       return respond(
           context,
           "list_steps",
           {"context_id": context_id},
           lambda: context.list_steps(context_id),
           record=False,
       )
   ```

4. Update the tool lists: `TOOLS` in `tests/mcp/test_tools.py`, the tool count
   in `tests/e2e/test_stdio.py`, and the table in `README.md`.

Use `record=False` for tools that only read. A recorded tool must return an
`Outcome` with `context_id` set, or nothing is stored.

A new group of tools gets its own module in `tools/` with a `register` function,
called from `create_server` in `server.py`.

## Replace an adapter

Write a class with the same methods as the port (`ports/auth.py` or
`ports/context_store.py`) and pass it in `default_deps` in `server.py`. No base
class is needed.

## Rules

- Never `print()`. stdout carries the MCP protocol; use `logging`, which goes to
  stderr.
- Tokens and passwords never appear in results, stored steps or logs. `mask`
  hides values only by key name (`token`, `secret`, `password`), so do not put a
  secret in free text or under another key.
- An error's message is not returned or logged, only its type.
- Keep it simple: choose code a newcomer to Python can read.

## Tests

| Folder | What it tests |
| --- | --- |
| `tests/unit/` | Services and the SQLite store, without MCP |
| `tests/mcp/` | Tools through an in-memory MCP client |
| `tests/e2e/` | The real `xq-mcp` process over stdio |

## Before a pull request

```bash
uv build
uv run ruff check && uv run ruff format --check && uv run pyrefly check
uv run pytest
```

Features follow the xq-sdlc stages (intent, spec, plan, build) under
`intent/<feature>/`. Start with that folder's `summary.md`; see `CLAUDE.md`.
Keep pull requests small.
