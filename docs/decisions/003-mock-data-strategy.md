# ADR-003: Mock 数据优先策略

## 状态

已采纳 (2026-06-24)

## 背景

3 个 MCP Server 依赖外部数据源：
- 矿业新闻：mining.com RSS、S&P Global（可能被墙/限流）
- PDF 报告：NI 43-101 真实报告（需要下载/解析）
- 价格：LME/SHFE/上海钢联（登录墙 + 频控）

在 24 小时开发周期中，直接接入真实数据源风险极高。

## 决策

**初期使用高质量 Mock 数据，预留 DataSource 抽象接口。**

## 策略

### Mock 数据设计原则
1. **数据结构与真实源对齐**：Mock 数据的 schema 与真实 API 返回完全一致
2. **覆盖边界情况**：包含正常数据、缺失字段、异常值的全面测试用例
3. **可随时切换**：每个 MCP Server 内部通过 `DataSource` 抽象接口隔离

### DataSource 接口设计
```python
class DataSource(ABC):
    """数据源抽象基类"""
    @abstractmethod
    async def fetch(self, **params) -> dict: ...

class MockDataSource(DataSource):
    """Mock 实现 — 使用预置测试数据"""

class RealDataSource(DataSource):
    """真实实现 — 连接实际 API"""
```

### 切换方式
通过环境变量 `DATA_SOURCE=mock|real` 控制，不改代码。

## 选择原因

1. **降低外部依赖风险**：Mock 数据保证了 5 分钟内一定能跑起来（RUN.md 承诺）
2. **加快开发迭代**：无需处理反爬、限流、登录，专注于 MCP 协议和 Agent 逻辑
3. **离线可运行**：评审者无需配置 API Key 即可验证
4. **平滑迁移路径**：DataSource 抽象确保 Mock → Real 切换不需要重构

## 影响

- 每个 MCP Server 的 `tools.py` 通过 `DataSource` 接口获取数据
- `docker-compose.yml` 中默认注入 `DATA_SOURCE=mock`
- Mock 数据文件存放在各模块的 `mock_data/` 目录下
