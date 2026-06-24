# CLAUDE.md — agent 模块级上下文

> **本文件专供 Claude Code 在处理 Agent 编排与日报生成相关任务时使用。处理其他模块的任务时不应加载此上下文。**

---

## 模块定位

`agent` 是矿权日报 Agent 的核心编排层。通过 LangGraph 构建有状态工作流，统一调度 3 个 MCP Server，调用 LLM 生成结构化 Markdown 日报。

## 技术栈

- **编排框架**: LangGraph ≥ 0.2
- **状态管理**: `TypedDict` + `Annotated` (operator.add)
- **MCP 客户端**: 自写轻量客户端 `mcp_client.py`，支持 stdio 或 HTTP 传输
- **LLM 调用**: 通过 LangChain ChatModel 抽象层（解耦具体模型）

## Agent 工作流 (StateGraph)

```
START
  │ 用户输入: "Pilbara 锂矿今日简报"
  ▼
[parse_input] ───────── Node ─────────────────
  输入: user_query: str
  输出: entity (矿产名), region, time_range
  逻辑: LLM 提取结构化参数
  │
  ▼
[parallel_fetch] ────── Node (并行) ──────────
  并行调用 3 个 MCP Server:
  ├─ Send → mining-news-mcp.search_news(entity, time_range.days)
  │         └→ fetch_article(top_result.url)
  ├─ Send → mineral-pdf-mcp.extract_resources(pdf_url)
  └─ Send → lme-price-mcp.get_trend(commodity_code, 30)
  │
  ▼
[merge_context] ─────── Node ─────────────────
  合并并行结果:
  - 去重新闻（按 URL）
  - 结构化上下文为统一 dict
  - 标记缺失数据（如 PDF 未找到则标记）
  │
  ▼
[generate_brief] ────── Node ─────────────────
  调用 LLM + brief_template.md
  生成 Markdown 日报四板块:
  1. 📰 新闻摘要
  2. 📊 储量数据
  3. 📈 价格走势
  4. ⚠️ 风险提示
  │
  ▼
[format_output] ─────── Node ─────────────────
  - 添加引用源链接
  - 添加生成时间戳
  - 校验 Markdown 格式
  │
  ▼
END → Markdown 日报
```

## 状态定义

```python
class AgentState(TypedDict):
    # 输入
    user_query: str

    # parse_input 输出
    entity: str              # 矿产名
    region: str              # 区域
    time_range: dict         # {"start": "2026-06-17", "end": "2026-06-24", "days": 7}

    # parallel_fetch 输出
    news_results: list[dict]
    resource_report: dict | None
    price_trend: dict | None

    # merge_context 输出
    merged_context: dict

    # generate_brief 输出
    brief_markdown: str

    # format_output 输出
    final_output: str        # 最终 Markdown 日报
    sources: list[str]       # 引用源链接列表
```

## 输入校验规则

在 `parse_input` 阶段必须校验：
1. `user_query` 不为空，长度 5-500
2. 必须能提取到至少一个矿产实体（通过 LLM 提取）
3. 如果无法提取矿产实体，返回提示要求用户重新输入

## 输出规范

### Markdown 日报模板

严格按照 `tools/prompts/brief_template.md` 生成，包含：
- 标题含 📋 emoji + 矿产名 + 日期
- 四个固定板块（新闻/储量/价格/风险）
- 每个数据点必须标注来源
- 引用源链接在最底部

### 风险提示规则

Agent 必须自动检测并提示以下风险：
- 价格短期大幅波动（>5%/日 或 >15%/月）
- 政策变动影响（搜索到"ban"/"restrict"/"export control"关键词）
- 储量数据存在 Inferred 占比过高（>50%）
- 数据缺失（如果某个 MCP Server 返回 error）

## 编码规范

### MCP 连接管理
```python
class MCPClientManager:
    """管理到 3 个 MCP Server 的连接池"""
    def __init__(self, config: MCPConfig):
        self.servers = {
            "mining-news": MCPConnection(config.mining_news),
            "mineral-pdf": MCPConnection(config.mineral_pdf),
            "lme-price": MCPConnection(config.lme_price),
        }

    async def call_tool(self, server: str, tool: str, **params) -> dict:
        """统一调用入口，自动处理重连与超时"""
```

### 超时与重试
- MCP Tool 超时: 30s
- 重试: 最多 2 次，间隔 1s
- 超时后标记该数据源为 `unavailable`，不影响其他源

### 日志格式
```
[Agent] 2026-06-24 10:00:00 - INFO - parse_input: entity=Pilbara Lithium, days=7
[Agent] 2026-06-24 10:00:01 - INFO - parallel_fetch: dispatching 3 MCP calls
[Agent] 2026-06-24 10:00:05 - INFO - merge_context: 12 news, 1 report, 30 price points
[Agent] 2026-06-24 10:00:08 - INFO - generate_brief: 1850 chars generated
```

## 测试要求
- 端到端测试：`python main.py "Pilbara 锂矿今日简报"` 输出完整 Markdown
- 异常测试：空输入、无效矿产名、MCP Server 超时模拟
- 输出格式校验：Markdown 必须含标题 + 四板块 + 源链接
- 测试文件：`tests/test_agent.py`
