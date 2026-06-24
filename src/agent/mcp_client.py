"""Agent MCP 客户端 — 管理到 3 个 MCP Server 的多连接.

支持:
- 通过 MCP SDK ClientSession (HTTP/SSE transport) 连接
- 自动超时与重试
- 连接池管理
"""

import asyncio
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 30.0
MAX_RETRIES = 2


@dataclass
class MCPConnection:
    """单个 MCP Server 连接."""
    name: str
    url: str
    description: str = ""

    async def call_tool(self, tool_name: str, **arguments: Any) -> dict:
        """调用 MCP Tool，自动处理超时与重试。

        使用 httpx 直接调用 FastMCP HTTP 端点。
        返回 {"status": "ok", "data": ...} 或 {"status": "error", "error": "..."}
        """
        last_error: Optional[str] = None

        for attempt in range(MAX_RETRIES + 1):
            try:
                async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
                    # FastMCP HTTP: POST /tools/{tool_name}
                    resp = await client.post(
                        f"{self.url}/tools/{tool_name}",
                        json=arguments,
                        headers={"Content-Type": "application/json"},
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        logger.debug("[mcp_client] %s.%s → OK", self.name, tool_name)
                        return data
                    else:
                        last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
                        logger.warning(
                            "[mcp_client] %s.%s → %s (attempt %d/%d)",
                            self.name, tool_name, last_error, attempt + 1, MAX_RETRIES + 1,
                        )
            except httpx.TimeoutException:
                last_error = "timeout"
                logger.warning(
                    "[mcp_client] %s.%s timeout (attempt %d/%d)",
                    self.name, tool_name, attempt + 1, MAX_RETRIES + 1,
                )
            except Exception as e:
                last_error = str(e)
                logger.warning(
                    "[mcp_client] %s.%s error: %s (attempt %d/%d)",
                    self.name, tool_name, e, attempt + 1, MAX_RETRIES + 1,
                )

            if attempt < MAX_RETRIES:
                await asyncio.sleep(1.0)

        logger.error("[mcp_client] %s.%s ALL RETRIES FAILED: %s", self.name, tool_name, last_error)
        return {"status": "error", "error": f"{self.name}.{tool_name} failed: {last_error}"}


@dataclass
class MCPClientManager:
    """管理到 3 个 MCP Server 的连接池."""
    connections: dict[str, MCPConnection] = field(default_factory=dict)

    def add(self, name: str, url: str, description: str = "") -> None:
        self.connections[name] = MCPConnection(name=name, url=url, description=description)

    async def call(self, server: str, tool: str, **kwargs: Any) -> dict:
        """统一调用入口."""
        conn = self.connections.get(server)
        if conn is None:
            return {"status": "error", "error": f"unknown server: {server}"}
        return await conn.call_tool(tool, **kwargs)

    async def call_all(self, calls: list[tuple[str, str, dict]]) -> list[dict]:
        """并行调用多个 Server Tool.

        Args:
            calls: [(server_name, tool_name, kwargs), ...]

        Returns:
            与输入顺序对应的结果列表
        """
        tasks = [self.call(server, tool, **kwargs) for server, tool, kwargs in calls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 将异常转为 error 响应
        processed = []
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                processed.append({"status": "error", "error": str(r)})
            else:
                processed.append(r)
        return processed

    def is_available(self, server: str) -> bool:
        return server in self.connections


def create_client_manager() -> MCPClientManager:
    """从环境变量创建 MCP 客户端管理器."""
    mgr = MCPClientManager()
    mgr.add(
        "mining-news",
        os.getenv("NEWS_MCP_URL", "http://localhost:8001"),
        "矿业新闻聚合",
    )
    mgr.add(
        "mineral-pdf",
        os.getenv("PDF_MCP_URL", "http://localhost:8002"),
        "NI 43-101 PDF 储量解析",
    )
    mgr.add(
        "lme-price",
        os.getenv("PRICE_MCP_URL", "http://localhost:8003"),
        "金属价格行情",
    )
    return mgr
