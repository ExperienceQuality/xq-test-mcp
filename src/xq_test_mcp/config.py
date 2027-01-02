"""Settings read from environment variables."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database: Path


def load_settings(env: Mapping[str, str] = os.environ) -> Settings:
    default = Path.home() / ".xq-test-mcp" / "context.db"
    return Settings(database=Path(env.get("XQ_MCP_DB") or default))
