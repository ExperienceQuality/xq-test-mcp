# server-skeleton: step-by-step guide

> Historical. This was written for building the skeleton by hand. The code differs (there is no envelope decorator and no `.squad/`). For current guidance read [CONTRIBUTING.md](../../CONTRIBUTING.md).

For someone who knows Java or TypeScript and is new to Python. `spec.md` says what to build; this says how to get there. Run every command from the repository root.

## Step 0: Python in five minutes

| Java / TypeScript | Python |
| --- | --- |
| package folder | folder with an empty `__init__.py` |
| `import { Book } from "./book"` | `from xq_test_mcp.services.book import Book` |
| `{ }` blocks | indentation (4 spaces) |
| `this` | `self`, written as the first method parameter |
| `interface` | `typing.Protocol` (no `implements` needed, matching methods is enough) |
| `record` | `@dataclass(frozen=True)` |
| `enum` | `enum.StrEnum` |
| `null` | `None`; optional type is `str | None` |
| npm / Maven | `uv` |
| JUnit / Jest | `pytest`: any `test_*` function in a `test_*.py` file, plain `assert` |

```python
from dataclasses import dataclass, field
from enum import StrEnum, auto
from typing import Protocol


class Genre(StrEnum):
    FICTION = auto()  # value is "fiction"
    HISTORY = auto()


@dataclass(frozen=True)
class Book:
    title: str
    genre: Genre
    secret: str = field(repr=False, default="")  # hidden when printed


class Shelf(Protocol):
    def add(self, book: Book) -> None: ...  # "..." means no body


class MemoryShelf:
    def __init__(self) -> None:  # constructor
        self._books: list[Book] = []

    def add(self, book: Book) -> None:
        self._books.append(book)
```

Type hints are not enforced when the code runs. `uv run pyrefly check` is what checks them.

## Step 1: Project setup

1. Create a branch: `git switch -c server-skeleton`
2. Add the library: `uv add "mcp<2"` (SDK v1, which has `FastMCP`; the quotes stop the shell reading `<`)
3. Add the tools: `uv add --dev pytest ruff pyrefly`
4. In `pyproject.toml`, under `[project.scripts]`, replace the `xq` line with:

   ```toml
   xq-mcp = "xq_test_mcp.main:run"
   ```

5. In the same file, add this so Ruff skips vendored files and the Python snippets in `intent/`:

   ```toml
   [tool.ruff]
   extend-exclude = [".claude", ".squad", "intent"]
   ```

6. Check: `uv sync`, then `uv run xq-mcp` (prints the greeting), then `uv run ruff check`.

`uv run pytest` reports "no tests ran" until step 3. That is expected.

## Step 2: Domain types and ports

1. Create the folders `services`, `ports`, `adapters` under `src/xq_test_mcp/`, each with an empty `__init__.py`. Add one to `tools` too.
2. Write `services/outcome.py`: `Status` and `Outcome` from the spec.
3. Write `ports/auth.py`: `TestUser` and `AuthService`.
4. Write `ports/context_store.py`: first `Scenario` and `Step` (decide the fields from the tool contracts table), then `ContextStore`.
5. Check: `uv run pyrefly check` and `uv run ruff format`.

A field for a dictionary needs a factory if it has a default: `field(default_factory=dict)`.

## Step 3: SQLite store

1. Write the first test before the store, in `tests/unit/test_sqlite_store.py`. `tmp_path` is a built-in pytest fixture that gives an empty folder:

   ```python
   def test_created_execution_exists(tmp_path):
       store = SqliteStore(tmp_path / "test.db")
       assert store.execution_exists(store.create_execution())
   ```

2. Run `uv run pytest` and watch it fail on the import.
3. Write `adapters/sqlite_store.py`. Create the tables in `__init__` with `CREATE TABLE IF NOT EXISTS`. You need three: executions, scenarios, steps.
4. Useful standard library pieces: `sqlite3`, `json.dumps` and `json.loads` for step input and response, `uuid.uuid4().hex` for ids.
5. One connection per operation:

   ```python
   with closing(sqlite3.connect(self._path, timeout=5)) as connection, connection:
       connection.execute("INSERT INTO books (title) VALUES (?)", (title,))
   ```

   `closing` (from `contextlib`) closes it; the second `connection` commits, or rolls back on error. `(title,)` is a one-item tuple, so keep the comma. Always use `?`, never string formatting.
6. Turn on WAL once with `PRAGMA journal_mode=WAL`.
7. Write `config.py`: read `os.environ.get("XQ_MCP_DB", <your default>)`.
8. Add one test per method, plus the two-instances test from the spec.

## Step 4: Services

1. Write `adapters/fake_auth.py`.
2. Write `services/context.py`. Take the store and auth in the constructor, typed as the **ports**, not the adapters:

   ```python
   class ContextService:
       def __init__(self, store: ContextStore, auth: AuthService) -> None:
   ```

3. Write one method, test it, then the next: `start_execution`, `start_scenario`, `end_scenario`, `get_context`.
4. Write `services/report.py`. For "worst status", a dictionary giving each status a rank plus `max(statuses, key=rank.get)` is enough.
5. Tests: see the list in the spec.

pytest may warn that it cannot collect `TestUser` because its name starts with `Test`. Add `__test__ = False` inside the class to silence it.

## Step 5: Tools and server

1. Write `tools/envelope.py`. First `ToolResult`, a pydantic model (`class ToolResult(BaseModel):` with four typed fields).
2. Then the decorator. A decorator is a function that takes a function and returns a replacement:

   ```python
   def logged(function):
       @functools.wraps(function)  # keeps name, docstring and signature
       def wrapper(*args, **kwargs):  # any arguments
           print("before")  # example only; the server must not print
           return function(*args, **kwargs)
       return wrapper
   ```

   Yours needs the services or store as well, so wrap it in one more function that takes them and returns the decorator.
3. The design puzzle (recording `start_scenario`): one option is to let `Outcome` carry a `context_id` that is used for recording and not copied into `ToolResult`.
4. Write `tools/lifecycle.py` with one tool first:

   ```python
   def register(mcp: FastMCP, services: Services) -> None:
       @mcp.tool()
       def start_execution() -> ToolResult:
           """Start a test execution."""  # agents see this as the description
   ```

   Decorator order: `@mcp.tool()` on top, your envelope decorator under it.
5. Write `server.py` with `create_server`, which returns a `FastMCP` object: `mcp = FastMCP("xq-test-mcp")`. Then update `main.py`: `create_server(...).run()` starts stdio. Send logs to stderr: `logging.basicConfig(stream=sys.stderr, level=logging.INFO)`.6. First MCP test, in `tests/mcp/test_tools.py`. `create_connected_server_and_client_session` connects a client to the server in memory:

   ```python
   import pytest
   from mcp import ClientSession
   from mcp.shared.memory import create_connected_server_and_client_session


   @pytest.fixture
   def anyio_backend():
       return "asyncio"


   @pytest.mark.anyio
   async def test_lists_tools(tmp_path):
       async with create_connected_server_and_client_session(create_server(...)) as session:
           result = await session.list_tools()
       assert {tool.name for tool in result.tools} == {"start_execution"}
   ```

7. Add the other four tools one at a time. Read results from `result.structuredContent` (camelCase, as in the SDK). In a test, call a tool with `await session.call_tool("start_execution", {})`.

## Step 6: stdio test and documents

1. In `tests/e2e/`, write the same list-tools test over a real process. Import `ClientSession` and `StdioServerParameters` from `mcp`, and `stdio_client` from `mcp.client.stdio`:

   ```python
   params = StdioServerParameters(
       command="uv",
       args=["run", "xq-mcp"],
       env={**os.environ, "XQ_MCP_DB": str(tmp_path / "test.db")},
   )
   async with stdio_client(params) as (read, write):
       async with ClientSession(read, write) as session:
           await session.initialize()
           result = await session.list_tools()
   ```

   Include `os.environ` in `env` so `uv` is still found.
2. Update `README.md` and `.squad/MEMORY.md`.
3. Run everything:

   ```bash
   uv run ruff check && uv run ruff format --check && uv run pyrefly check && uv run pytest
   ```

## When you are stuck

- `ModuleNotFoundError`: check for a missing `__init__.py`, then run `uv sync`.
- `IndentationError`: mixed or uneven spaces.
- `TypeError: ... missing 1 required positional argument: 'self'`: you called a method on the class instead of an instance.
- Ask for a review after any step.

## References

- [Python tutorial](https://docs.python.org/3/tutorial/), [dataclasses](https://docs.python.org/3/library/dataclasses.html), [sqlite3](https://docs.python.org/3/library/sqlite3.html), [typing.Protocol](https://docs.python.org/3/library/typing.html#typing.Protocol)
- [uv projects](https://docs.astral.sh/uv/guides/projects/), [pytest](https://docs.pytest.org/en/stable/getting-started.html), [AnyIO testing](https://anyio.readthedocs.io/en/stable/testing.html)
- [MCP Python SDK v1.30.0 (`mcp<2`)](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/README.md)

The Python snippets are illustrations and were not run. The Ruff exclusion in step 1 was tried with the locally installed Ruff 0.17.8.
