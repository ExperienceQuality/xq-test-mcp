"""Entry point of the xq-mcp command."""

import logging
import sys

from xq_test_mcp.config import load_settings
from xq_test_mcp.server import create_server, default_deps


def run() -> None:
    # stdout carries the MCP protocol, so logs go to stderr
    logging.basicConfig(stream=sys.stderr, level=logging.INFO)
    create_server(default_deps(load_settings())).run()
