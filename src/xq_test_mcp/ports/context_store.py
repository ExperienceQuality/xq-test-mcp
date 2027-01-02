"""Persistence port for executions, scenarios and steps."""

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class Scenario:
    context_id: str
    execution_id: str
    scenario_id: str
    subject: str
    ended: bool


@dataclass(frozen=True)
class Step:
    tool: str
    input: dict[str, Any]
    status: str
    response: dict[str, Any]
    time: str


class ContextStore(Protocol):
    """What a store must provide. `...` means there is no code here."""

    def create_execution(self) -> str: ...

    def execution_exists(self, execution_id: str) -> bool: ...

    def create_scenario(
        self, execution_id: str, scenario_id: str, subject: str
    ) -> str: ...

    def get_scenario(self, context_id: str) -> Scenario | None: ...

    def end_scenario(self, context_id: str) -> bool:
        """End a running scenario. False if it was already ended or is unknown."""
        ...

    def add_step(self, context_id: str, step: Step) -> None: ...

    def list_steps(self, context_id: str) -> list[Step]: ...

    def list_scenarios(self, execution_id: str) -> list[Scenario]: ...
