"""The five lifecycle tools.

`@mcp.tool()` publishes a function as an MCP tool. The function's name,
arguments, return type and docstring are what the client sees.
"""

from mcp.server.fastmcp import FastMCP

from xq_test_mcp.services.context import ContextService
from xq_test_mcp.services.report import ReportService
from xq_test_mcp.tools.envelope import ToolResult, respond


def register(mcp: FastMCP, context: ContextService, report: ReportService) -> None:
    # `lambda: ...` hands the work to `respond` without running it yet,
    # so that `respond` can catch its errors.

    @mcp.tool()
    def start_execution() -> ToolResult:
        """Start a test execution. Call once, from the main agent."""
        return respond(
            context,
            "start_execution",
            {},
            lambda: context.start_execution(),
        )

    @mcp.tool()
    def start_scenario(execution_id: str, scenario_id: str) -> ToolResult:
        """Start one scenario. Returns the context_id for its later calls."""
        return respond(
            context,
            "start_scenario",
            {"execution_id": execution_id, "scenario_id": scenario_id},
            lambda: context.start_scenario(execution_id, scenario_id),
        )

    @mcp.tool()
    def end_scenario(context_id: str) -> ToolResult:
        """End a scenario and get its result."""
        return respond(
            context,
            "end_scenario",
            {"context_id": context_id},
            lambda: context.end_scenario(context_id),
        )

    @mcp.tool()
    def get_context(context_id: str) -> ToolResult:
        """Read the state of a scenario. Not recorded as a step."""
        return respond(
            context,
            "get_context",
            {"context_id": context_id},
            lambda: context.get_context(context_id),
            record=False,
        )

    @mcp.tool()
    def get_report(execution_id: str) -> ToolResult:
        """Report every scenario of an execution."""
        return respond(
            context,
            "get_report",
            {"execution_id": execution_id},
            lambda: report.get_report(execution_id),
            record=False,
        )
