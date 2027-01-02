"""Authentication port. The real service is not designed yet."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class TestUser:
    __test__ = False  # not a pytest test class

    subject: str
    access_token: str = field(repr=False)


class AuthService(Protocol):
    """What an auth implementation must provide. Like a Java or Swift interface."""

    def get_user(self, scenario_id: str) -> TestUser: ...

    def renew(self, user: TestUser) -> TestUser: ...
