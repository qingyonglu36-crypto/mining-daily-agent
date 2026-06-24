"""Agent LangGraph 状态图 — 矿权日报生成工作流.

流程:
    parse_input → parallel_fetch → merge_context → generate_brief → format_output
"""

import asyncio
import json
import logging
import operator
import os
from datetime import date
from typing import Annotated, Any, Optional, TypedDict

from langgraph.graph import END, StateGraph

from src.agent.mcp_client import MCPClientManager, create_client_manager
from src.agent.prompts import (
    PARSE_INPUT_PROMPT,
    GENERATE_BRIEF_PROMPT,
    RISK_DETECTION_INSTRUCTIONS,
)

logger = logging.getLogger(__name__)


# ============================================================
# Agent 状态定义
# ============================================================

class AgentState(TypedDict):
    user_query: str                              # 用户输入
    entity: str                                  # 矿产名
    commodity_code: str                          # 商品代码
    region: str                                  # 区域
    time_range_days: int                         # 时间范围
    pdf_hint: str                                # PDF 项目名提示
    news_results: Annotated[list[dict], operator.add]   # 新闻结果
    resource_report: Optional[dict]              # 储量报告
    price_trend: Optional[dict]                  # 价格趋势
    merged_context: dict                         # 合并后的上下文
    brief_markdown: str                          # 生成简报
    final_output: str                            # 最终输出
    sources: list[str]                           # 引用源
    errors: Annotated[list[str], operator.add]   # 错误收集


# ============================================================
# 节点定义
# ============================================================

def _get_llm():
    """延迟加载 LLM，仅在 generate_brief 时需要.

    默认使用 DeepSeek API (OpenAI 兼容协议).
    通过环境变量配置:
        LLM_API_KEY  — API Key
        LLM_BASE_URL — API Base URL (默认 https://api.deepseek.com)
        LLM_MODEL    — 模型名 (默认 deepseek-chat)
    """
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=os.getenv("LLM_MODEL", "deepseek-chat"),
        temperature=0.3,
        max_tokens=2048,
        api_key=os.getenv("LLM_API_KEY", ""),
        base_url=os.getenv("LLM_BASE_URL", "https://api.deepseek.com"),
    )


async def parse_input(state: AgentState) -> dict:
    """Node 1: 解析用户查询，提取结构化参数。

    先用规则快速解析，失败时用 LLM 兜底。
    """
    logger.info("[Agent] parse_input: %s", state["user_query"])
    query = state["user_query"]

    # 规则优先：匹配已知矿产名
    entity = "unknown"
    commodity_code = "unknown"
    region = "Global"
    time_range_days = 7
    pdf_hint = "unknown"

    query_lower = query.lower()

    # 简易规则匹配
    rules = [
        (["pilbara", "pilgangoora"], "Pilbara Lithium", "SPODUMENE-SC6", "Australia", "Pilgangoora"),
        (["congo", "钴", "cobalt"], "Congo Cobalt", "COBALT-METAL", "Congo", "unknown"),
        (["chile", "智利", "copper", "铜"], "Chile Copper", "LME-COPPER", "Chile", "unknown"),
        (["zinc", "锌"], "Zinc", "LME-ZINC", "Global", "unknown"),
        (["nickel", "镍"], "Nickel", "LME-NICKEL", "Indonesia", "unknown"),
        (["gold", "金", "barrick", "newmont"], "Gold", "unknown", "Global", "Pueblo Viejo"),
        (["iron", "铁矿石", "铁"], "Iron Ore", "MYSTEEL-FE62", "Global", "unknown"),
    ]

    for keywords, ent, code, reg, hint in rules:
        if any(kw in query_lower for kw in keywords):
            entity, commodity_code, region, pdf_hint = ent, code, reg, hint
            break

    # 如果规则没匹配到，尝试 LLM
    if entity == "unknown":
        try:
            llm = _get_llm()
            resp = await llm.ainvoke(
                PARSE_INPUT_PROMPT.format(user_query=query)
            )
            # 提取 JSON
            text = resp.content if hasattr(resp, "content") else str(resp)
            text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            parsed = json.loads(text)
            entity = parsed.get("entity", "unknown")
            commodity_code = parsed.get("commodity_code", "unknown")
            region = parsed.get("region", "Global")
            time_range_days = parsed.get("time_range_days", 7)
            pdf_hint = parsed.get("pdf_hint", "unknown")
        except Exception as e:
            logger.warning("[Agent] parse_input LLM fallback failed: %s", e)

    return {
        "entity": entity,
        "commodity_code": commodity_code,
        "region": region,
        "time_range_days": time_range_days,
        "pdf_hint": pdf_hint,
        "errors": [],
    }


async def _parallel_fetch_embedded(entity: str, days: int, commodity: str, pdf_hint: str) -> dict:
    """Embedded 模式: 直接导入并调用 tool 函数 (无需 MCP Server 运行).

    当 MCP HTTP Server 不在线时自动回退到此模式。
    """
    from src.mining_news_mcp.tools import search_news as _search_news
    from src.mining_news_mcp.tools import fetch_article as _fetch_article
    from src.lme_price_mcp.tools import get_trend as _get_trend
    from src.mineral_pdf_mcp.tools import extract_resources as _extract_resources

    logger.info("[Agent] using embedded mode (direct tool calls)")

    news_data: list[dict] = []
    price_data = None
    resource_data = None
    errors: list[str] = []

    # 并行执行 3 个查询 (asyncio.gather)
    async def do_news():
        r = await _search_news(query=entity, days=days)
        if r.status == "ok":
            results = r.data.get("results", [])
            # 抓取 top 3 全文
            for item in results[:3]:
                url = item.get("url", "")
                if url:
                    ar = await _fetch_article(url=url)
                    if ar.status == "ok":
                        item["full_text"] = ar.data.get("full_text", "")
            return results
        else:
            errors.append(f"news: {r.error}")
            return []

    async def do_price():
        try:
            r = await _get_trend(commodity=commodity, days=max(days, 30))
        except Exception:
            # commodity code in parse may not match, try generic
            r = await _get_trend(commodity="LME-COPPER", days=max(days, 30))
        if r.status == "ok":
            return r.data
        else:
            errors.append(f"price: {r.error}")
            return None

    async def do_pdf():
        if pdf_hint == "unknown":
            return None
        # 遍历已知报告找匹配
        from src.mineral_pdf_mcp.parser import _MOCK_REPORTS
        for url, report in _MOCK_REPORTS.items():
            if pdf_hint.lower() in report.project_name.lower() or pdf_hint.lower() in url.lower():
                r = await _extract_resources(pdf_url=url)
                if r.status == "ok":
                    return r.data
        return None

    news_data, price_data, resource_data = await asyncio.gather(
        do_news(), do_price(), do_pdf()
    )

    return {
        "news_results": news_data if news_data else [],
        "resource_report": resource_data,
        "price_trend": price_data,
        "errors": errors,
    }


async def parallel_fetch(state: AgentState) -> dict:
    """Node 2: 并行调用 3 个 MCP Server (HTTP 优先，失败自动回退 embedded)."""
    entity = state["entity"]
    days = state["time_range_days"]
    pdf_hint = state["pdf_hint"]
    commodity = state["commodity_code"]

    logger.info("[Agent] parallel_fetch: entity=%s, days=%d", entity, days)

    # 先尝试 MCP HTTP
    mcp = create_client_manager()
    calls: list[tuple[str, str, dict]] = [
        ("mining-news", "search_news", {"query": entity, "days": days}),
        ("lme-price", "get_trend", {"commodity": commodity, "days": max(days, 30)}),
    ]
    if pdf_hint != "unknown":
        calls.append(("mineral-pdf", "extract_resources", {
            "pdf_url": f"https://www.{pdf_hint.lower().replace(' ', '')}.com/ni43-101-report.pdf",
        }))

    results = await mcp.call_all(calls)

    # 检查是否所有 MCP 调用都失败了 → 回退到 embedded
    all_failed = all(r.get("status") != "ok" for r in results)
    if all_failed:
        logger.info("[Agent] all MCP servers unavailable, falling back to embedded mode")
        return await _parallel_fetch_embedded(entity, days, commodity, pdf_hint)

    # MCP 模式正常解析
    errors: list[str] = []
    news_data = results[0].get("data", {}).get("results", []) if results[0].get("status") == "ok" else []
    if not news_data:
        errors.append(f"news: {results[0].get('error', 'unknown')}")

    price_data = results[1].get("data") if results[1].get("status") == "ok" else None
    if price_data is None:
        errors.append(f"price: {results[1].get('error', 'unknown')}")

    resource_data = None
    if len(results) > 2:
        if results[2].get("status") == "ok":
            resource_data = results[2].get("data")
        else:
            errors.append(f"pdf: {results[2].get('error', 'unknown')}")

    return {
        "news_results": news_data if news_data else [],
        "resource_report": resource_data,
        "price_trend": price_data,
        "errors": errors,
    }


async def merge_context(state: AgentState) -> dict:
    """Node 3: 合并并行结果，结构化上下文."""
    logger.info("[Agent] merge_context: %d news, resource=%s, price=%s",
                len(state.get("news_results", [])),
                "yes" if state.get("resource_report") else "no",
                "yes" if state.get("price_trend") else "no",
                )

    # 去重新闻 (按 URL)
    seen = set()
    unique_news = []
    for item in state.get("news_results", []):
        url = item.get("url", "")
        if url and url not in seen:
            seen.add(url)
            unique_news.append(item)

    # 提取引用源
    sources = [item.get("url", "") for item in unique_news if item.get("url")]
    if state.get("resource_report"):
        src_url = state["resource_report"].get("source_url", "")
        if src_url:
            sources.append(src_url)

    return {
        "merged_context": {
            "news": unique_news,
            "resource": state.get("resource_report"),
            "price": state.get("price_trend"),
            "entity": state["entity"],
            "region": state["region"],
            "date": date.today().strftime("%Y-%m-%d"),
            "errors": state.get("errors", []),
        },
        "sources": sources,
        "errors": [],
    }


async def generate_brief(state: AgentState) -> dict:
    """Node 4: 调用 LLM 生成 Markdown 日报."""
    logger.info("[Agent] generate_brief")

    ctx = state["merged_context"]
    entity = ctx.get("entity", "Unknown")
    region = ctx.get("region", "Global")
    today = ctx.get("date", date.today().strftime("%Y-%m-%d"))

    # 格式化新闻上下文
    news_items = ctx.get("news", [])
    if news_items:
        news_lines = []
        for item in news_items[:10]:
            news_lines.append(
                f"- [{item.get('title', 'N/A')}]({item.get('url', '')}) | "
                f"来源: {item.get('source', 'N/A')} | "
                f"日期: {item.get('published_at', 'N/A')}"
            )
            if item.get("full_text"):
                news_lines.append(f"  摘要: {item['full_text'][:200]}...")
        news_context = "\n".join(news_lines)
    else:
        news_context = "暂无新闻数据"

    # 格式化储量上下文
    resource = ctx.get("resource")
    if resource:
        resource_context = json.dumps(resource, ensure_ascii=False, indent=2)
    else:
        resource_context = "暂无储量数据"

    # 格式化价格上下文
    price = ctx.get("price")
    if price:
        trend = price.get("trend", {})
        prices = price.get("prices", [])
        price_context = (
            f"趋势: {trend.get('direction', 'N/A')} "
            f"({trend.get('change_pct', 0):+.1f}%), "
            f"波动率: {trend.get('volatility', 'N/A')}, "
            f"区间: {trend.get('low', 0)} - {trend.get('high', 0)}\n"
            f"最近价格: {json.dumps(prices[-3:] if prices else [], ensure_ascii=False)}"
        )
    else:
        price_context = "暂无价格数据"

    prompt = GENERATE_BRIEF_PROMPT.format(
        entity=entity,
        region=region,
        date=today,
        news_context=news_context,
        resource_context=resource_context,
        price_context=price_context,
    ) + RISK_DETECTION_INSTRUCTIONS

    try:
        llm = _get_llm()
        resp = await llm.ainvoke(prompt)
        brief = resp.content if hasattr(resp, "content") else str(resp)
    except Exception as e:
        logger.error("[Agent] generate_brief LLM call failed: %s", e)
        brief = f"""# 🏔️ {entity} 矿权日报 — {today}

## ⚠️ 简报生成失败
LLM 调用失败: {e}

## 原始数据
- 新闻: {len(news_items)} 条
- 储量: {'有' if resource else '无'}
- 价格: {'有' if price else '无'}
"""

    return {"brief_markdown": brief.strip(), "errors": []}


async def format_output(state: AgentState) -> dict:
    """Node 5: 格式化最终输出，添加元数据."""
    brief = state.get("brief_markdown", "")
    sources = state.get("sources", [])
    errors = state.get("errors", [])
    entity = state.get("entity", "Unknown")
    today = date.today().strftime("%Y-%m-%d")

    # 添加引用源
    if sources:
        source_lines = "\n".join(f"- [{url}]({url})" for url in sources if url)
        brief += f"\n\n---\n\n## 🔗 数据来源\n{source_lines}"

    # 添加错误标注
    if errors:
        error_lines = "\n".join(f"- ⚠️ {e}" for e in errors)
        brief += f"\n\n## ⚠️ 数据质量说明\n{error_lines}"

    # 添加脚注
    brief += f"\n\n---\n*本日报由 矿权日报 Agent 自动生成 | 生成时间: {today} | 免责声明: 仅供信息参考，不构成投资建议*"

    return {
        "final_output": brief,
        "errors": [],
    }


# ============================================================
# 构建 LangGraph 状态图
# ============================================================


def build_graph() -> StateGraph:
    """构建并编译 Agent 状态图."""
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("parse_input", parse_input)
    workflow.add_node("parallel_fetch", parallel_fetch)
    workflow.add_node("merge_context", merge_context)
    workflow.add_node("generate_brief", generate_brief)
    workflow.add_node("format_output", format_output)

    # 定义边
    workflow.set_entry_point("parse_input")
    workflow.add_edge("parse_input", "parallel_fetch")
    workflow.add_edge("parallel_fetch", "merge_context")
    workflow.add_edge("merge_context", "generate_brief")
    workflow.add_edge("generate_brief", "format_output")
    workflow.add_edge("format_output", END)

    return workflow.compile()
