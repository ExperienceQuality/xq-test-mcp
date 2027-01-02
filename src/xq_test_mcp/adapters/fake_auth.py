"""Stand-in for the authentication service. Nothing here is a real credential."""

import uuid

from xq_test_mcp.ports.auth import TestUser


class FakeAuth:
    def get_user(self, scenario_id: str) -> TestUser:
        return TestUser(f"fake-user-{scenario_id}", _fake_token())

    def renew(self, user: TestUser) -> TestUser:
        return TestUser(user.subject, _fake_token())


def _fake_token() -> str:
    return f"fake-token-{uuid.uuid4().hex}"
