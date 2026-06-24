"""mining-news-mcp — MCP Server 入口."""

import logging
import os
import sys

from mcp.server.fastmcp import FastMCP

from src.mining_news_mcp.tools import search_news, fetch_article

logger = logging.getLogger(__name__)

PORT = int(os.getenv("MCP_PORT", "8001"))
TRANSPORT = os.getenv("MCP_TRANSPORT", "streamable-http")

mcp = FastMCP("mining-news-mcp", host="0.0.0.0", port=PORT)


def register_tools() -> None:
    mcp.tool()(search_news)
    mcp.tool()(fetch_article)
    logger.info("[mining-news-mcp] tools: search_news, fetch_article")


def main() -> None:
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
        format="[%(asctime)s] %(levelname)s %(message)s",
        stream=sys.stderr,
    )
    register_tools()
    logger.info("[mining-news-mcp] transport=%s port=%d", TRANSPORT, PORT)
    mcp.run(transport=TRANSPORT)


if __name__ == "__main__":
    main()
