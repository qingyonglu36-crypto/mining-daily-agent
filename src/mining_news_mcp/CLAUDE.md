# CLAUDE.md — mining-news-mcp 模块级上下文

> **本文件专供 Claude Code 在处理新闻聚合相关任务时使用。处理其他模块的任务时不应加载此上下文。**

---

## 模块定位

`mining-news-mcp` 是矿权日报 Agent 的新闻数据源。通过 MCP 协议对外暴露 `search_news` 和 `fetch_article` 两个工具。

## 技术栈

- **MCP 框架**: FastMCP ≥ 2.0
- **HTTP 客户端**: httpx (async)
- **HTML 解析**: BeautifulSoup4
- **数据格式**: 返回结构化 `dict`，字段见 `NewsItem` 模型

## 接口规范

### `search_news(query: str, days: int = 7) -> dict`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `query` | str | 是 | 搜索关键词，如 "Pilbara lithium" / "铜矿 智利" / "REE export" |
| `days` | int | 否 | 搜索最近 N 天，默认 7，最大 90 |

返回值:
```json
{
  "status": "ok",
  "data": {
    "results": [
      {
        "title": "...",
        "url": "https://...",
        "source": "mining.com",
        "published_at": "2026-06-23T10:30:00Z",
        "summary": "..."
      }
    ],
    "total": 42,
    "query": "Pilbara lithium",
    "days": 7
  }
}
```

### `fetch_article(url: str) -> dict`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `url` | str | 是 | 新闻文章 URL，必须是白名单域名 |

返回值:
```json
{
  "status": "ok",
  "data": {
    "title": "...",
    "url": "https://...",
    "full_text": "...",
    "tags": ["lithium", "Pilbara"],
    "related_companies": ["Pilbara Minerals", "Ganfeng Lithium"],
    "fetched_at": "2026-06-24T00:00:00Z"
  }
}
```

## 新闻源白名单

| 源 | 域名 | 接入方式 | 状态 |
|----|------|---------|------|
| Mining.com | mining.com | RSS | Mock 可用 |
| S&P Global Mining | spglobal.com | RSS | Mock 可用 |
| Reuters Commodities | reuters.com | RSS | Mock 可用 |
| 上海有色网 | news.smm.cn | API | 预留 |

## 编码规范

### 错误处理
```python
# ✅ 正确：try/except 包裹，返回结构化错误
async def search_news(query: str, days: int = 7) -> dict:
    try:
        results = await datasource.search(query, days)
        return {"status": "ok", "data": results}
    except Exception as e:
        logger.error(f"[mining-news-mcp] search_news failed: {e}")
        return {"status": "error", "error": str(e)}

# ❌ 错误：直接抛异常
async def search_news(query: str, days: int = 7) -> dict:
    results = await datasource.search(query, days)  # 可能抛异常
```

### 参数校验
- `query` 不能为空，长度 1-200
- `days` 范围 1-90
- `url` 必须以 `http(s)://` 开头，域名必须在白名单中

### URL 白名单校验
```python
ALLOWED_DOMAINS = [
    "mining.com", "www.mining.com",
    "spglobal.com", "www.spglobal.com",
    "reuters.com", "www.reuters.com",
]
```

## 测试要求

- 每个 tool 至少 2 个测试用例（正常 + 异常）
- Mock 数据需覆盖：空结果、多结果、字段缺失、超时
- 测试文件：`tests/test_news_mcp.py`
