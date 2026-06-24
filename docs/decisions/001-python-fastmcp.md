# ADR-001: 选择 Python + FastMCP 作为 MCP Server 技术栈

## 状态

已采纳 (2026-06-24)

## 背景

需要为矿权日报 Agent 构建 3 个 MCP Server。需要在 Python 和 TypeScript 之间做出选择。

## 决策

**选择 Python + FastMCP。**

## 可选方案

| 方案 | 优势 | 劣势 |
|------|------|------|
| **Python + FastMCP** (选中) | MCP 协议原生支持；生态成熟（pdfplumber/pdfminer 等 PDF 工具链）；开发效率高；团队熟悉 | 类型系统弱于 TS |
| TypeScript + MCP SDK | 类型安全；与前端生态打通 | PDF 解析生态弱；团队不熟悉 |

## 选择原因

1. **PDF 解析**：题 #3 需要 NI 43-101 PDF 解析，Python 的 `pdfplumber` + `pdfminer` + `camelot` 生态远优于 Node.js 的方案
2. **FastMCP** 是 MCP 官方推荐的 Python 实现，API 简洁，天然支持 stdio/HTTP 双传输
3. **开发速度**：24h 时间限制下，Python 的快速原型能力是关键
4. **LangGraph 兼容**：Agent 编排也用 Python，全栈统一语言

## 影响

- 所有 MCP Server 代码使用 Python ≥ 3.11
- 依赖管理统一通过 `requirements.txt`
- Docker 镜像基础统一为 `python:3.11-slim`
