import json
import logging

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from xq_test_mcp.server import Deps, create_server

pytestmark = pytest.mark.anyio

TOOLS = {
    "start_execution",
    "start_scenario",
    "end_scenario",
    "get_context",
    "get_report",
}


@pytest.fixture
def server(store, auth):
    return create_server(Deps(store, auth))


@pytest.fixture
async def client(server):
    async with create_connected_server_and_client_session(server) as session:
        yield session


async def call(client, tool, **arguments):
    result = await client.call_tool(tool, arguments)
    assert not result.isError
    return result.structuredContent


async def test_lists_five_tools_with_schemas(client):
    tools = {t.name: t for t in (await client.list_tools()).tools}

    assert set(tools) == TOOLS
    assert tools["start_scenario"].inputSchema["required"] == [
        "execution_id",
        "scenario_id",
    ]
    for tool in tools.values():
        assert tool.outputSchema is not None
        assert set(tool.outputSchema["properties"]) == {
            "scenario_id",
            "status",
            "instruction",
            "response",
        }


async def test_whole_flow_records_steps_without_tokens(client, store):
    execution = await call(client, "start_execution")
    execution_id = execution["response"]["execution_id"]
    assert execution["scenario_id"] is None

    started = await call(
        client, "start_scenario", execution_id=execution_id, scenario_id="S-1"
    )
    context_id = started["response"]["context_id"]
    seen = await call(client, "get_context", context_id=context_id)
    ended = await call(client, "end_scenario", context_id=context_id)
    report = await call(client, "get_report", execution_id=execution_id)

    assert ended["status"] == "passed"
    assert report["response"]["scenarios"][0]["step_count"] == 2
    steps = store.list_steps(context_id)
    assert [s.tool for s in steps] == ["start_scenario", "end_scenario"]
    assert steps[0].input == {"execution_id": execution_id, "scenario_id": "S-1"}
    everything = json.dumps([execution, started, seen, ended, report, repr(steps)])
    assert "fake-token" not in everything


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("start_scenario", {"execution_id": "nope", "scenario_id": "S-1"}),
        ("end_scenario", {"context_id": "nope"}),
        ("get_context", {"context_id": "nope"}),
        ("get_report", {"execution_id": "nope"}),
    ],
)
async def test_unknown_ids_use_the_envelope(client, tool, arguments):
    assert (await call(client, tool, **arguments))["status"] == "error"


async def test_exception_becomes_envelope_and_keeps_secrets_out(store, caplog):
    class BrokenAuth:
        def get_user(self, scenario_id):
            raise RuntimeError("token fake-token-123 rejected")

        def renew(self, user):
            return user

    server = create_server(Deps(store, BrokenAuth()))
    async with create_connected_server_and_client_session(server) as client:
        execution = await call(client, "start_execution")
        with caplog.at_level(logging.DEBUG):
            result = await call(
                client,
                "start_scenario",
                execution_id=execution["response"]["execution_id"],
                scenario_id="S-1",
            )

    assert result["status"] == "error"
    assert "RuntimeError" in result["instruction"]
    assert "fake-token" not in json.dumps(result) + caplog.text


async def test_schema_violation_is_rejected_before_the_tool(client):
    result = await client.call_tool("start_scenario", {})

    assert result.isError
    assert result.structuredContent is None


async def test_two_servers_on_one_database(database, auth):
    from xq_test_mcp.adapters.sqlite_store import SqliteStore

    first = create_server(Deps(SqliteStore(database), auth))
    second = create_server(Deps(SqliteStore(database), auth))
    async with create_connected_server_and_client_session(first) as main:
        execution = await call(main, "start_execution")
        execution_id = execution["response"]["execution_id"]
        async with create_connected_server_and_client_session(second) as sub:
            one = await call(
                main, "start_scenario", execution_id=execution_id, scenario_id="S-1"
            )
            two = await call(
                sub, "start_scenario", execution_id=execution_id, scenario_id="S-2"
            )
            seen = await call(
                sub, "get_context", context_id=one["response"]["context_id"]
            )
        report = await call(main, "get_report", execution_id=execution_id)

    assert one["response"] != two["response"]
    assert seen["response"]["scenario_id"] == "S-1"
    assert len(report["response"]["scenarios"]) == 2
