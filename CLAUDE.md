# CLAUDE.md — 矿权日报 Agent 项目级 AI 上下文

> **写给 Claude Code 的项目核心工作手册。聚焦全局规范与模块索引，细节在各模块的 CLAUDE.md 中。**

---

## 项目概述

**矿权日报 Agent**：基于 MCP 协议，通过 3 个专用 MCP Server（新闻、PDF 储量、价格）聚合多源矿业数据，由 LangGraph Agent 编排生成结构化 Markdown 日报。

## 全局技术栈

| 类别 | 选型 | 版本约束 |
|------|------|---------|
| 语言 | Python | ≥ 3.11 |
| MCP 框架 | FastMCP | ≥ 2.0 |
| Agent 编排 | LangGraph | ≥ 1.0 |
| LLM 调用 | langchain-openai（兼容 OpenAI 协议模型，可配 Claude / DeepSeek 等） | ≥ 1.0 |
| 容器化 | Docker + Docker Compose V2 | — |
| PDF 解析 | pdfplumber | ≥ 0.10 |

## 核心编码规范

### Python 编码原则
- 类型注解：所有函数参数与返回值必须有类型注解
- 异步优先：MCP Server 使用 async/await
- 错误处理：每个 MCP tool 函数内部必须 try/except，返回结构化错误信息而非抛异常
- 日志：使用 `logging` 模块，统一格式 `[模块名] 时间 - 级别 - 消息`
- 配置：通过环境变量注入，严禁硬编码密钥/URL

### MCP 规范
- Tool 命名：`snake_case`，动词在前（`search_news`, `fetch_article`, `get_price`）
- Tool 返回：统一返回 `dict` 或 `str`，包含 `status`/`data`/`error` 字段
- Server 端口：`mining-news-mcp: 8001` / `mineral-pdf-mcp: 8002` / `lme-price-mcp: 8003`

### 安全红线（不可违反）
1. **禁止**将 API Key / Token 写入代码或提交到仓库
2. **禁止**在 MCP Tool 中执行任意 shell 命令
3. **禁止**在 PDF 解析中执行未经过滤的用户输入
4. **禁止**绕过 Agent 的输入校验层

## 模块索引

处理具体任务时，请优先阅读对应模块的 CLAUDE.md：

| 模块 | 路径 | CLAUDE.md | 职责 |
|------|------|-----------|------|
| 新闻聚合 MCP | `src/mining_news_mcp/` | [CLAUDE.md](src/mining_news_mcp/CLAUDE.md) | 矿业新闻搜索、文章抓取 |
| PDF 储量 MCP | `src/mineral_pdf_mcp/` | [CLAUDE.md](src/mineral_pdf_mcp/CLAUDE.md) | NI 43-101 储量数据抽取 |
| 价格行情 MCP | `src/lme_price_mcp/` | [CLAUDE.md](src/lme_price_mcp/CLAUDE.md) | 金属价格查询与趋势分析 |
| Agent 编排 | `src/agent/` | [CLAUDE.md](src/agent/CLAUDE.md) | LangGraph 工作流编排、简报生成 |
| 共享数据模型 | `src/shared/` | — | Pydantic 接口契约、DataSource 抽象 |

关键架构决策记录在 `docs/decisions/` 中：
- [001 — 为什么选 Python + FastMCP](docs/decisions/001-python-fastmcp.md)
- [002 — 为什么选 LangGraph 做 Agent 编排](docs/decisions/002-langgraph-agent.md)
- [003 — Mock 数据策略](docs/decisions/003-mock-data-strategy.md)

整体架构设计见 [docs/architecture.md](docs/architecture.md)。

## 提交流程

```bash
# 1. 先在对应模块下修改
# 2. 运行模块级测试
# 3. 通过 pre-commit hook 自动检查
# 4. 提交信息格式: <type>(<scope>): <message>
#    例如: feat(mining-news-mcp): add RSS source for mining.com
```

提交类型：`feat` / `fix` / `docs` / `refactor` / `test` / `chore`
作用域：`mining-news-mcp` / `mineral-pdf-mcp` / `lme-price-mcp` / `agent` / `docs` / `infra`

## 常用 Skills

| Skill | 用途 | 触发方式 |
|-------|------|---------|
| `code-review` | 代码评审 | 调用 `.claude/skills/code-review/SKILL.md` |
| `add-mcp-tool` | 新增 MCP Tool | 调用 `.claude/skills/add-mcp-tool/SKILL.md` |
| `release` | 版本发布 | 调用 `.claude/skills/release/SKILL.md` |

## 快速验证

```bash
# 启动全部服务
docker compose up -d

# 运行 Agent 测试查询
cd src/agent && python main.py "Pilbara 锂矿今日简报"

# 验证 MCP 连通性
bash tools/scripts/test_mcp.sh
```
