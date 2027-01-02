"""Composition root: the only module that picks implementations."""

from dataclasses import dataclass

from mcp.server.fastmcp import FastMCP

from xq_test_mcp.adapters.fake_auth import FakeAuth
from xq_test_mcp.adapters.sqlite_store import SqliteStore
from xq_test_mcp.config import Settings
from xq_test_mcp.ports.auth import AuthService
from xq_test_mcp.ports.context_store import ContextStore
from xq_test_mcp.services.context import ContextService
from xq_test_mcp.services.report import ReportService
from xq_test_mcp.tools import lifecycle


@dataclass(frozen=True)
class Deps:
    store: ContextStore
    auth: AuthService


def default_deps(settings: Settings) -> Deps:
    return Deps(SqliteStore(settings.database), FakeAuth())


def create_server(deps: Deps) -> FastMCP:
    mcp = FastMCP("xq-test-mcp")
    context = ContextService(deps.store, deps.auth)
    report = ReportService(deps.store)
    lifecycle.register(mcp, context, report)
    return mcp
