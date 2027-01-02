"""Summary of one execution."""

from xq_test_mcp.ports.context_store import ContextStore, Scenario
from xq_test_mcp.services.outcome import Outcome, Status, worst


class ReportService:
    def __init__(self, store: ContextStore) -> None:
        self._store = store

    def get_report(self, execution_id: str) -> Outcome:
        if not self._store.execution_exists(execution_id):
            return Outcome(Status.ERROR, "Unknown execution_id.")
        scenarios = self._store.list_scenarios(execution_id)
        return Outcome(
            Status.PASSED,
            "Summarise the scenario results for the user.",
            {
                "execution_id": execution_id,
                "scenarios": [self._summary(s) for s in scenarios],
            },
        )

    def _summary(self, scenario: Scenario) -> dict[str, object]:
        steps = self._store.list_steps(scenario.context_id)
        return {
            "scenario_id": scenario.scenario_id,
            "context_id": scenario.context_id,
            "result": worst(s.status for s in steps),
            "step_count": len(steps),
            "ended": scenario.ended,
        }
