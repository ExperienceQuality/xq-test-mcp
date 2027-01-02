import pytest

from xq_test_mcp.adapters.fake_auth import FakeAuth
from xq_test_mcp.adapters.sqlite_store import SqliteStore


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def database(tmp_path):
    return tmp_path / "context.db"


@pytest.fixture
def store(database):
    return SqliteStore(database)


@pytest.fixture
def auth():
    return FakeAuth()
