# 矿权日报 Agent — 架构设计文档

## 1. 系统概述

矿权日报 Agent 是一个基于 MCP (Model Context Protocol) 的智能日报生成系统。系统由 3 个专用 MCP Server 和 1 个 LangGraph Agent Client 组成，通过标准化的 MCP 协议实现工具发现与调用。

## 2. 架构全景图

```
┌─────────────────────────────────────────────────────────────┐
│                      User / Claude Desktop                    │
│                   "Pilbara 锂矿今日简报"                       │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                   Agent Client (LangGraph)                    │
│                                                              │
│   parse_input ──→ parallel_fetch ──→ merge ──→ generate      │
│                                                              │
│   MCP Client (多连接管理)                                     │
│   ├── mining-news-mcp  (stdio/http)                          │
│   ├── mineral-pdf-mcp  (stdio/http)                          │
│   └── lme-price-mcp    (stdio/http)                          │
└──────┬────────────────┬──────────────────┬──────────────────┘
       │                │                  │
       ▼                ▼                  ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ mining-news  │ │ mineral-pdf  │ │ lme-price    │
│    -mcp      │ │    -mcp      │ │    -mcp      │
│              │ │              │ │              │
│ search()     │ │ extract_     │ │ get_price()  │
│ fetch_art()  │ │ resources()  │ │ get_trend()  │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                  │
       ▼                ▼                  ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ 新闻源 Mock  │ │ PDF 样本     │ │ 价格源 Mock  │
│ (mining.com, │ │ (NI 43-101   │ │ (LME, SHFE,  │
│  RSS feeds)  │ │  报告模板)   │ │  Mysteel)    │
└──────────────┘ └──────────────┘ └──────────────┘
```

## 3. 组件说明

### 3.1 MCP Server : mining-news-mcp (端口 8001)

**职责**：矿业新闻搜索与全文抓取

| 工具 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| `search_news` | `query: str, days: int` | `list[NewsItem]` | 按关键词和时间范围搜索新闻 |
| `fetch_article` | `url: str` | `Article` | 抓取单篇文章全文与结构化信息 |

**数据模型**:
```python
class NewsItem:
    title: str
    url: str
    source: str          # mining.com / S&P Global / Reuters
    published_at: datetime
    summary: str

class Article(NewsItem):
    full_text: str
    tags: list[str]
    related_companies: list[str]
```

### 3.2 MCP Server : mineral-pdf-mcp (端口 8002)

**职责**：NI 43-101 矿权报告 PDF 解析，储量数据抽取

| 工具 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| `extract_resources` | `pdf_url: str` | `ResourceReport` | 抽取 Indicated/Inferred 储量 |

**数据模型**:
```python
class ResourceReport:
    project_name: str
    report_date: str
    indicated: ResourceEstimate
    inferred: ResourceEstimate
    source_url: str
    needs_human_review: bool = False  # 解析失败时自动标记，触发人工审核

class ResourceEstimate:
    ore_tonnage_mt: float
    grade: float
    grade_unit: str                # "% Li₂O" | "g/t Au" | "% Cu"
    metal_content: float | None
    metal_unit: str | None
```

### 3.3 MCP Server : lme-price-mcp (端口 8003)

**职责**：金属/矿产价格查询与趋势分析

| 工具 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| `get_price` | `commodity: str, date: str` | `PricePoint` | 查询指定日期价格 |
| `get_trend` | `commodity: str, days: int` | `list[PricePoint]` | 获取近期价格趋势 |

**数据模型**:
```python
class PricePoint:
    commodity: str        # 商品代码: LME-COPPER / LME-ZINC / SHFE-LI / MYSTEEL-FE62
    date: str
    price: float
    currency: str         # USD / CNY
    unit: str             # per tonne / per lb
    change_pct: float     # 日涨跌幅 (%)
```

### 3.4 Agent Client (LangGraph)

**职责**：编排 MCP Tool 调用，生成结构化日报

**状态图流程**:

```
START
  │
  ▼
[parse_input]  解析用户查询
  │  - 提取矿产名 (如 Pilbara Lithium)
  │  - 提取区域 (如 Australia)
  │  - 确定时间范围 (默认 7 天)
  │
  ▼
[parallel_fetch]  并行调用 3 个 MCP Server
  ├── mining-news-mcp.search_news("Pilbara lithium", 7)
  │   └── fetch_article(top_3_urls)
  ├── mineral-pdf-mcp.extract_resources(pdf_url)
  └── lme-price-mcp.get_trend("lithium", 30)
  │
  ▼
[merge_context]  合并并行结果
  │  - 去重新闻
  │  - 对齐时间线
  │  - 结构化上下文
  │
  ▼
[generate_brief]  LLM 生成 Markdown 简报
  │  - 模板: tools/prompts/brief_template.md
  │  - 四大内容板块 + 引用源: 新闻摘要 / 储量数据 / 价格走势 / 风险提示 / 引用源
  │
  ▼
[format_output]  格式化 Markdown + 添加引用源链接 + 元数据
  │
  ▼
END  → 输出 Markdown 日报
```

## 4. 数据流

```
1. 用户输入自然语言查询
2. Agent parse_input 提取结构化参数
3. Agent 通过 MCP Client 同时连接 3 个 Server
4. 每个 Server 执行对应 Tool，返回结构化 JSON
5. Agent merge_context 合并去重
6. Agent generate_brief 调用 LLM 生成日报
7. Agent format_output 附加源链接
8. 返回 Markdown 格式日报
```

## 5. 部署架构

```
docker-compose.yml
├── mining-news-mcp    (container, port 8001)
├── mineral-pdf-mcp    (container, port 8002)
├── lme-price-mcp      (container, port 8003)
└── agent              (container, 按需运行或常驻)
```

网络模式：bridge，Server 间无需互相通信，仅 Agent 访问所有 Server。

每个 MCP Server 在启动时自动注册 FastMCP 内置 `/health` 端点，返回 `{"status": "ok"}`。

**数据模型定义**: 所有数据模型（`NewsItem`, `ResourceReport`, `PricePoint` 等）的权威定义在 `src/shared/models.py`（Pydantic BaseModel），本文档中的模型描述为简化参考。

## 6. 扩展点

- **数据源接入**：每个 MCP Server 内部通过抽象 DataSource 接口支持 mock 数据到真实 API 的无缝切换
- **Skill 扩展**：通过 `.claude/skills/` 新增工作流
- **新增 MCP Server**：遵循项目 MCP 规范，在 `src/` 下新增模块即可
