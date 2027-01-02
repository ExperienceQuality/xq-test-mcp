"""SQLite implementation of ContextStore. All SQL lives here."""

import json
import sqlite3
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from xq_test_mcp.ports.context_store import Scenario, Step

_SCHEMA = """
CREATE TABLE IF NOT EXISTS executions (execution_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS scenarios (
    context_id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL REFERENCES executions,
    scenario_id TEXT NOT NULL,
    subject TEXT NOT NULL,
    ended INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    context_id TEXT NOT NULL REFERENCES scenarios,
    tool TEXT NOT NULL,
    input TEXT NOT NULL,
    status TEXT NOT NULL,
    response TEXT NOT NULL,
    time TEXT NOT NULL
);
"""

_SCENARIO_COLUMNS = "context_id, execution_id, scenario_id, subject, ended"


class SqliteStore:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript(_SCHEMA)

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection]:
        """One short transaction on its own connection; waits 5s on a locked file."""
        connection = sqlite3.connect(self._path, timeout=5)
        try:
            with connection:  # commits, or rolls back if there was an error
                yield connection  # the caller's `with` block runs here
        finally:
            connection.close()

    def create_execution(self) -> str:
        execution_id = uuid.uuid4().hex
        with self._connect() as connection:
            connection.execute("INSERT INTO executions VALUES (?)", (execution_id,))
        return execution_id

    def execution_exists(self, execution_id: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM executions WHERE execution_id = ?", (execution_id,)
            ).fetchone()
        return row is not None

    def create_scenario(self, execution_id: str, scenario_id: str, subject: str) -> str:
        context_id = uuid.uuid4().hex
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO scenarios (context_id, execution_id, scenario_id, subject)"
                " VALUES (?, ?, ?, ?)",
                (context_id, execution_id, scenario_id, subject),
            )
        return context_id

    def get_scenario(self, context_id: str) -> Scenario | None:
        with self._connect() as connection:
            row = connection.execute(
                f"SELECT {_SCENARIO_COLUMNS} FROM scenarios WHERE context_id = ?",
                (context_id,),
            ).fetchone()
        return _scenario(row) if row else None

    def end_scenario(self, context_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE scenarios SET ended = 1 WHERE context_id = ? AND ended = 0",
                (context_id,),
            )
        return cursor.rowcount == 1

    def add_step(self, context_id: str, step: Step) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO steps (context_id, tool, input, status, response, time)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (
                    context_id,
                    step.tool,
                    json.dumps(step.input),
                    step.status,
                    json.dumps(step.response),
                    step.time,
                ),
            )

    def list_steps(self, context_id: str) -> list[Step]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT tool, input, status, response, time FROM steps"
                " WHERE context_id = ? ORDER BY id",
                (context_id,),
            ).fetchall()
        return [
            Step(tool, json.loads(input_), status, json.loads(response), time)
            for tool, input_, status, response, time in rows
        ]

    def list_scenarios(self, execution_id: str) -> list[Scenario]:
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT {_SCENARIO_COLUMNS} FROM scenarios"
                " WHERE execution_id = ? ORDER BY rowid",
                (execution_id,),
            ).fetchall()
        return [_scenario(row) for row in rows]


def _scenario(row: tuple[str, str, str, str, int]) -> Scenario:
    context_id, execution_id, scenario_id, subject, ended = row
    return Scenario(context_id, execution_id, scenario_id, subject, bool(ended))
