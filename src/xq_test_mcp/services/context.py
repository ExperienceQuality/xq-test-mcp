"""Rules for executions, scenarios and steps."""

from datetime import UTC, datetime
from typing import Any

from xq_test_mcp.ports.auth import AuthService
from xq_test_mcp.ports.context_store import ContextStore, Step
from xq_test_mcp.services.outcome import Outcome, Status, worst


class ContextService:
    def __init__(self, store: ContextStore, auth: AuthService) -> None:
        self._store = store
        self._auth = auth

    def start_execution(self) -> Outcome:
        execution_id = self._store.create_execution()
        return Outcome(
            Status.PASSED,
            "Next, give this execution_id and a scenario id to each subagent,"
            " which calls start_scenario.",
            {"execution_id": execution_id},
        )

    def start_scenario(self, execution_id: str, scenario_id: str) -> Outcome:
        if not self._store.execution_exists(execution_id):
            return Outcome(
                Status.ERROR,
                "Unknown execution_id. Call start_execution first.",
                scenario_id=scenario_id,
            )
        user = self._auth.get_user(scenario_id)
        context_id = self._store.create_scenario(
            execution_id, scenario_id, user.subject
        )
        return Outcome(
            Status.PASSED,
            "Next, send only this context_id. Call end_scenario when finished.",
            {"context_id": context_id},
            scenario_id,
            context_id,
        )

    def end_scenario(self, context_id: str) -> Outcome:
        scenario = self._store.get_scenario(context_id)
        if scenario is None:
            return _unknown_context()
        if not self._store.end_scenario(context_id):
            return Outcome(
                Status.ERROR,
                "This scenario already ended. Call get_report for its result.",
                scenario_id=scenario.scenario_id,
            )
        steps = self._store.list_steps(context_id)
        return Outcome(
            Status.PASSED,
            "Scenario ended. Report the result to the main agent.",
            # step_count includes this call, which is recorded after it returns
            {"result": worst(s.status for s in steps), "step_count": len(steps) + 1},
            scenario.scenario_id,
            context_id,
        )

    def get_context(self, context_id: str) -> Outcome:
        scenario = self._store.get_scenario(context_id)
        if scenario is None:
            return _unknown_context()
        return Outcome(
            Status.PASSED,
            "Next, continue the scenario or call end_scenario.",
            {
                "execution_id": scenario.execution_id,
                "scenario_id": scenario.scenario_id,
                "subject": scenario.subject,
                "ended": scenario.ended,
                "step_count": len(self._store.list_steps(context_id)),
            },
            scenario.scenario_id,
        )

    def scenario_id_of(self, context_id: str) -> str | None:
        scenario = self._store.get_scenario(context_id)
        return scenario.scenario_id if scenario else None

    def record(
        self, context_id: str, tool: str, input_: dict[str, Any], outcome: Outcome
    ) -> None:
        """Store one step. Calls without a known scenario are not recorded."""
        if self._store.get_scenario(context_id) is None:
            return
        time = datetime.now(UTC).isoformat()
        self._store.add_step(
            context_id,
            Step(tool, input_, outcome.status, outcome.response, time),
        )


def _unknown_context() -> Outcome:
    return Outcome(Status.ERROR, "Unknown context_id. Call start_scenario first.")
