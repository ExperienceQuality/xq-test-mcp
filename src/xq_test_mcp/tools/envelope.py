"""Gives every tool the same response shape.

Each tool passes `respond` the function that does the work. `respond` runs it,
hides secrets, records the step and returns a `ToolResult`.
"""

import logging
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from pydantic import BaseModel

from xq_test_mcp.services.context import ContextService
from xq_test_mcp.services.outcome import Outcome, Status

logger = logging.getLogger(__name__)

_SECRET_WORDS = ("token", "secret", "password")


# What every tool returns to the MCP client. A comment and not a docstring,
# because a docstring would be published in each tool's output schema.
class ToolResult(BaseModel):
    scenario_id: str | None
    status: Status
    instruction: str
    response: dict[str, Any]


def respond(
    context: ContextService,
    tool: str,
    arguments: dict[str, Any],
    work: Callable[[], Outcome],
    *,
    record: bool = True,
) -> ToolResult:
    """Run `work` for the tool named `tool` and wrap what happens."""
    try:
        outcome = work()
    except Exception as error:  # noqa: BLE001 - every failure gets the same shape
        outcome = _failure(context, tool, arguments, error)

    # Copy of the outcome with secrets hidden. Used for both record and result.
    outcome = replace(outcome, response=mask(outcome.response))

    if record:
        _record(context, tool, arguments, outcome)

    return ToolResult(
        scenario_id=outcome.scenario_id,
        status=outcome.status,
        instruction=outcome.instruction,
        response=outcome.response,
    )


def mask(value: Any) -> Any:
    """Return a copy of `value` with anything stored under a secret key hidden."""
    if isinstance(value, list):
        return [mask(item) for item in value]
    if not isinstance(value, dict):
        return value

    masked = {}
    for key, item in value.items():
        if _is_secret(key):
            masked[key] = "***"
        else:
            masked[key] = mask(item)
    return masked


def _is_secret(key: str) -> bool:
    return any(word in key.lower() for word in _SECRET_WORDS)


def _failure(
    context: ContextService,
    tool: str,
    arguments: dict[str, Any],
    error: Exception,
) -> Outcome:
    # Only the type of the error: its message can carry a token.
    name = type(error).__name__
    logger.error("%s failed with %s", tool, name)

    context_id = arguments.get("context_id")
    scenario_id = arguments.get("scenario_id")
    if context_id and not scenario_id:
        try:
            scenario_id = context.scenario_id_of(context_id)
        except Exception:  # noqa: BLE001 - the first failure matters more
            logger.error("could not look up the scenario for %s", tool)

    return Outcome(
        Status.ERROR,
        f"{tool} could not run ({name}). See the server logs.",
        scenario_id=scenario_id,
        context_id=context_id,
    )


def _record(
    context: ContextService,
    tool: str,
    arguments: dict[str, Any],
    outcome: Outcome,
) -> None:
    if outcome.context_id is None:
        return
    try:
        context.record(outcome.context_id, tool, mask(arguments), outcome)
    except Exception as error:  # noqa: BLE001 - still return the result
        logger.error("could not record %s: %s", tool, type(error).__name__)
