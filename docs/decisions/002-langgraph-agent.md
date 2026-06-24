# ADR-002: 选择 LangGraph 作为 Agent 编排框架

## 状态

已采纳 (2026-06-24)

## 背景

Agent Client 需要编排多步工作流：接收用户查询 → 并行调用 3 个 MCP Server → 合并上下文 → 生成日报。需要选择合适的编排方案。

## 决策

**选择 LangGraph。**

## 可选方案

| 方案 | 优势 | 劣势 |
|------|------|------|
| **LangGraph** (选中) | 有状态图编排，并行节点天然支持；可视化调试；与 LangChain 生态集成 | 有一定学习曲线；依赖较重 |
| 自写 ReAct 循环 | 轻量，无额外依赖；完全可控 | 需自行处理状态管理、错误恢复、并行逻辑 |
| 简单 Pipeline | 最简实现，无框架开销 | 无法处理复杂分支和条件跳转 |

## 选择原因

1. **并行执行**：Agent 需要同时调用 3 个 MCP Server，LangGraph 的并行节点 (`Send`) 天然支持，无需手写 `asyncio.gather` 编排
2. **状态管理**：LangGraph 的 `StateGraph` 自动管理 Agent 状态流转，减少了大量模板代码
3. **可扩展**：未来如果需要增加条件分支（如"储量不明时跳过该板块"），LangGraph 的 `conditional_edges` 能轻松实现
4. **调试能力**：LangSmith 集成可追踪每一步的输入输出，24h 开发中快速定位问题
5. **MCP 兼容**：LangGraph 本身通过 Tool 抽象调用 MCP，解耦合理

## 影响

- Agent 层依赖 `langgraph` + `langchain-core`
- 工作流定义在 `src/agent/graph.py`，入口在 `src/agent/main.py`
- 支持通过 LangSmith 追踪 Agent 执行链路（可选）
