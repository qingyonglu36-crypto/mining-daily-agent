"""mineral-pdf-mcp — MCP Server 入口."""

import logging
import os
import sys

from mcp.server.fastmcp import FastMCP

from src.mineral_pdf_mcp.tools import extract_resources

logger = logging.getLogger(__name__)

PORT = int(os.getenv("MCP_PORT", "8002"))
TRANSPORT = os.getenv("MCP_TRANSPORT", "streamable-http")

mcp = FastMCP("mineral-pdf-mcp", host="0.0.0.0", port=PORT)


def register_tools() -> None:
    mcp.tool()(extract_resources)
    logger.info("[mineral-pdf-mcp] tools: extract_resources")


def main() -> None:
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
        format="[%(asctime)s] %(levelname)s %(message)s",
        stream=sys.stderr,
    )
    register_tools()
    logger.info("[mineral-pdf-mcp] transport=%s port=%d", TRANSPORT, PORT)
    mcp.run(transport=TRANSPORT)


if __name__ == "__main__":
    main()
