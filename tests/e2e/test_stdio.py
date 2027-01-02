import json
import os
import subprocess

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

pytestmark = pytest.mark.anyio


@pytest.fixture
def environment(database):
    return {**os.environ, "XQ_MCP_DB": str(database)}


async def test_command_serves_the_tools(environment):
    server = StdioServerParameters(
        command="uv", args=["run", "xq-mcp"], env=environment
    )

    async with (
        stdio_client(server) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        tools = (await session.list_tools()).tools
        result = await session.call_tool("start_execution", {})

    assert len(tools) == 5
    assert result.structuredContent is not None
    assert result.structuredContent["status"] == "passed"


def test_stdout_carries_only_protocol_messages(environment):
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    process = subprocess.Popen(
        ["uv", "run", "xq-mcp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=environment,
        text=True,
    )
    assert process.stdin and process.stdout
    try:
        for message in messages:
            process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()
        lines = []
        while not any(json.loads(line).get("id") == 2 for line in lines):
            line = process.stdout.readline()
            assert line, "server closed stdout early"
            lines.append(line)
        process.stdin.close()
        lines += process.stdout.read().splitlines()
        process.wait(timeout=10)
    finally:
        process.kill()

    assert all(json.loads(line)["jsonrpc"] == "2.0" for line in lines)
