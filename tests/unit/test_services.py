import pytest

from xq_test_mcp.ports.context_store import Step
from xq_test_mcp.services.context import ContextService
from xq_test_mcp.services.outcome import Outcome, Status
from xq_test_mcp.services.report import ReportService


@pytest.fixture
def context(store, auth):
    return ContextService(store, auth)


@pytest.fixture
def report(store):
    return ReportService(store)


def begin(context, scenario_id="S-1", execution_id=None):
    execution_id = execution_id or context.start_execution().response["execution_id"]
    started = context.start_scenario(execution_id, scenario_id)
    context.record(started.context_id, "start_scenario", {}, started)
    return execution_id, started.response["context_id"]


def add_step(store, context_id, status):
    store.add_step(context_id, Step("check", {}, status, {}, "2027-01-02T00:00:00"))


def test_full_flow(context, report):
    execution_id, context_id = begin(context)

    ended = context.end_scenario(context_id)
    context.record(ended.context_id, "end_scenario", {}, ended)

    assert ended.status == Status.PASSED
    assert ended.response == {"result": "passed", "step_count": 2}
    assert report.get_report(execution_id).response == {
        "execution_id": execution_id,
        "scenarios": [
            {
                "scenario_id": "S-1",
                "context_id": context_id,
                "result": "passed",
                "step_count": 2,
                "ended": True,
            }
        ],
    }


def test_unknown_ids_are_errors(context, report):
    assert context.start_scenario("nope", "S-1").status == Status.ERROR
    assert context.end_scenario("nope").status == Status.ERROR
    assert context.get_context("nope").status == Status.ERROR
    assert report.get_report("nope").status == Status.ERROR


def test_ending_twice_is_an_error_and_is_not_recorded(context, store):
    _, context_id = begin(context)
    context.end_scenario(context_id)

    again = context.end_scenario(context_id)

    assert again.status == Status.ERROR
    assert again.context_id is None


@pytest.mark.parametrize(
    ("statuses", "result"),
    [
        (["passed", "failed"], "failed"),
        (["error", "failed", "passed"], "error"),
    ],
)
def test_worst_step_status_wins(context, report, store, statuses, result):
    execution_id, context_id = begin(context)
    for status in statuses:
        add_step(store, context_id, status)

    scenario = report.get_report(execution_id).response["scenarios"][0]

    assert scenario["result"] == result
    assert scenario["ended"] is False


def test_scenarios_are_isolated(context):
    execution_id, first = begin(context, "S-1")
    _, second = begin(context, "S-2", execution_id)

    one = context.get_context(first).response
    two = context.get_context(second).response

    assert (one["scenario_id"], two["scenario_id"]) == ("S-1", "S-2")
    assert one["subject"] != two["subject"]
    assert "access_token" not in one


def test_record_ignores_unknown_context(context, store):
    context.record("nope", "check", {}, Outcome(Status.PASSED, "ok"))

    assert store.list_steps("nope") == []


def test_fake_token_is_hidden_and_renewable(auth):
    user = auth.get_user("S-1")

    assert user.access_token not in repr(user)
    assert auth.renew(user).access_token != user.access_token
