"""DataSource 抽象接口 — 隔离 Mock 与 Real 数据源."""

from abc import ABC, abstractmethod
from typing import Any


class DataSource(ABC):
    """数据源抽象基类。所有 MCP Server 通过此接口获取数据，
    实现 MockDataSource 和 RealDataSource 的无缝切换。"""

    @abstractmethod
    async def fetch(self, **params: Any) -> dict[str, Any]:
        """获取数据。各子类实现具体的数据获取逻辑。"""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """数据源名称（用于日志和调试）。"""
        ...


class MockDataSource(DataSource):
    """Mock 实现 — 返回预置测试数据。

    确保数据结构与 RealDataSource 完全一致。"""

    def __init__(self, name: str, mock_data: dict[str, Any] | None = None) -> None:
        self._name = name
        self._data = mock_data or {}

    @property
    def name(self) -> str:
        return self._name

    async def fetch(self, **params: Any) -> dict[str, Any]:
        """从预置数据中查找匹配项。"""
        return self._data
