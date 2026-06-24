# 矿权日报 Agent (Mining Daily Brief Agent)

基于 **MCP (Model Context Protocol)** 协议构建的智能矿权日报生成系统。输入矿产名称，自动聚合新闻、储量数据、价格行情，输出结构化 Markdown 简报。

---

## 项目定位

面向矿业分析师、投资机构、矿权持有者的 AI 驱动日报工具。系统通过 3 个专用 MCP Server 完成多源数据采集，由 LangGraph 编排的 Agent 统一调度，最终生成包含新闻摘要、储量数据、价格走势、风险提示的专业日报。

## 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| MCP Server ×3 | Python + FastMCP | 新闻聚合 / PDF 储量解析 / 价格行情 |
| Agent 编排 | Python + LangGraph | 有状态图编排，并行调用 MCP Tools |
| 容器化 | Docker + docker-compose | 一键启动全部服务 |
| 协议 | MCP (Model Context Protocol) | 标准化 AI-Tool 交互 |

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 一键启动所有服务
docker compose up -d

# 3. 运行 Agent
cd src/agent
python main.py "给我生成一份关于 Pilbara 锂矿的今日简报"
```

或直接参考 [RUN.md](RUN.md) 中的 5 分钟启动指南。

## 项目结构

```
mining-daily-agent/
├── README.md                 # 本文件 — 人类开发者手册
├── CLAUDE.md                 # Claude Code 项目级 AI 上下文
├── RUN.md                    # 5 分钟快速启动指南
├── mcp-config.json           # MCP 配置（可接 Claude Desktop / Cursor）
├── docker-compose.yml        # 容器编排
├── requirements.txt          # Python 依赖
│
├── docs/                     # 项目文档
│   ├── architecture.md       # 整体架构设计
│   ├── decisions/            # 架构决策记录 (ADR)
│   └── runbooks/             # 运维与故障处理手册
│
├── .claude/                  # Claude Code 专属配置
│   ├── settings.json         # 全局行为规则
│   ├── hooks/                # 自动化护栏
│   └── skills/               # 标准化工作流
│
├── tools/                    # 可复用工具集
│   ├── scripts/              # 启动 / 测试脚本
│   └── prompts/              # 模块化 Prompt 模板
│
└── src/                      # 源代码
    ├── mining_news_mcp/      # MCP Server 1: 新闻聚合
    ├── mineral_pdf_mcp/      # MCP Server 2: PDF 储量解析
    ├── lme_price_mcp/        # MCP Server 3: 价格行情
    └── agent/                # Agent Client (LangGraph 编排)
```

## MCP Server 概览

| # | Server | 核心工具 | 功能 |
|---|--------|---------|------|
| 1 | `mining-news-mcp` | `search(query, days)` · `fetch_article(url)` | 矿业新闻聚合 |
| 2 | `mineral-pdf-mcp` | `extract_resources(pdf_url)` | NI 43-101 储量数据抽取 |
| 3 | `lme-price-mcp` | `get_price(commodity, date)` · `get_trend(commodity, days)` | 金属价格行情 |

## Agent 工作流

```
用户输入: "Pilbara 锂矿今日简报"
    ↓
[1] 解析查询 → 提取矿产名/区域/时间范围
    ↓
[2] 并行调用 3 个 MCP Server
    ├── search_news + fetch_article
    ├── extract_resources
    └── get_price + get_trend
    ↓
[3] 上下文合并
    ↓
[4] LLM 生成 Markdown 简报
    ├── 新闻摘要
    ├── 储量数据
    ├── 价格走势
    └── 风险提示
    ↓
[5] 输出: 结构化日报 + 引用源链接
```

## 验证

- 通过 MCP Inspector 验证每个 Server 的 tool 调用
- `mcp-config.json` 可直接导入 Claude Desktop / Cursor 验证连通性
- `docker-compose up` 一键启动，5 分钟内可运行

## 许可证

MIT
