from xq_test_mcp.adapters.sqlite_store import SqliteStore
from xq_test_mcp.ports.context_store import Step


def test_execution_round_trip(tmp_path):
    store = SqliteStore(tmp_path / "context.db")

    execution_id = store.create_execution()

    assert store.execution_exists(execution_id)
    assert not store.execution_exists("unknown")


def test_scenario_and_steps_round_trip(tmp_path):
    store = SqliteStore(tmp_path / "context.db")
    execution_id = store.create_execution()
    context_id = store.create_scenario(execution_id, "S-1", "user-1")
    step = Step("start_scenario", {"a": 1}, "passed", {"b": [2]}, "2027-01-02T00:00:00")

    store.add_step(context_id, step)

    scenario = store.get_scenario(context_id)
    assert scenario is not None
    assert (scenario.scenario_id, scenario.subject, scenario.ended) == (
        "S-1",
        "user-1",
        False,
    )
    assert store.list_steps(context_id) == [step]
    assert store.list_scenarios(execution_id) == [scenario]
    assert store.get_scenario("unknown") is None


def test_scenario_ends_only_once(tmp_path):
    store = SqliteStore(tmp_path / "context.db")
    context_id = store.create_scenario(store.create_execution(), "S-1", "user-1")

    assert store.end_scenario(context_id)
    assert not store.end_scenario(context_id)
    assert not store.end_scenario("unknown")


def test_two_instances_share_one_file(tmp_path):
    first = SqliteStore(tmp_path / "context.db")
    second = SqliteStore(tmp_path / "context.db")

    execution_id = first.create_execution()
    context_id = second.create_scenario(execution_id, "S-1", "user-1")

    assert first.get_scenario(context_id) == second.get_scenario(context_id)
