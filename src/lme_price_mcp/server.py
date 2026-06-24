"""lme-price-mcp — MCP Server 入口."""

import logging
import os
import sys

from mcp.server.fastmcp import FastMCP

from src.lme_price_mcp.tools import get_price, get_trend

logger = logging.getLogger(__name__)

PORT = int(os.getenv("MCP_PORT", "8003"))
TRANSPORT = os.getenv("MCP_TRANSPORT", "streamable-http")

mcp = FastMCP("lme-price-mcp", host="0.0.0.0", port=PORT)


def register_tools() -> None:
    mcp.tool()(get_price)
    mcp.tool()(get_trend)
    logger.info("[lme-price-mcp] tools: get_price, get_trend")


def main() -> None:
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
        format="[%(asctime)s] %(levelname)s %(message)s",
        stream=sys.stderr,
    )
    register_tools()
    logger.info("[lme-price-mcp] transport=%s port=%d", TRANSPORT, PORT)
    mcp.run(transport=TRANSPORT)


if __name__ == "__main__":
    main()
