"""Result of a service call, independent of MCP."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Status(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"


def worst(statuses: Iterable[str]) -> Status:
    """Worst status wins: error, then failed, then passed."""
    found = set(statuses)
    if Status.ERROR in found:
        return Status.ERROR
    if Status.FAILED in found:
        return Status.FAILED
    return Status.PASSED


@dataclass(frozen=True)
class Outcome:
    status: Status
    instruction: str
    response: dict[str, Any] = field(default_factory=dict)
    scenario_id: str | None = None
    context_id: str | None = None
    """Scenario the call is recorded under. Never copied into the tool result."""
