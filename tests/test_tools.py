"""MCP Tool 单元测试 — 覆盖正常流程与异常边界."""

import asyncio
import pytest

from src.mining_news_mcp.tools import search_news, fetch_article
from src.mineral_pdf_mcp.tools import extract_resources
from src.lme_price_mcp.tools import get_price, get_trend


# ============================================================
# search_news
# ============================================================

@pytest.mark.asyncio
async def test_search_news_normal():
    r = await search_news("lithium", days=7)
    assert r.status == "ok"
    assert r.data["total"] > 0
    assert len(r.data["results"]) > 0
    assert r.data["query"] == "lithium"


@pytest.mark.asyncio
async def test_search_news_empty_query():
    r = await search_news("", days=7)
    assert r.status == "error"


@pytest.mark.asyncio
async def test_search_news_invalid_days():
    r = await search_news("copper", days=0)
    assert r.status == "error"
    r = await search_news("copper", days=100)
    assert r.status == "error"


@pytest.mark.asyncio
async def test_search_news_no_results():
    r = await search_news("nonexistent_xyz_mineral_12345", days=7)
    assert r.status == "ok"
    assert r.data["total"] == 0


# ============================================================
# fetch_article
# ============================================================

@pytest.mark.asyncio
async def test_fetch_article_normal():
    r = await fetch_article("https://www.mining.com/pilbara-minerals-q2-output-2026")
    assert r.status == "ok"
    assert "full_text" in r.data


@pytest.mark.asyncio
async def test_fetch_article_not_found():
    r = await fetch_article("https://www.mining.com/nonexistent-article")
    assert r.status == "error"


@pytest.mark.asyncio
async def test_fetch_article_bad_domain():
    r = await fetch_article("https://evil.com/article")
    assert r.status == "error"


# ============================================================
# extract_resources
# ============================================================

@pytest.mark.asyncio
async def test_extract_resources_normal():
    r = await extract_resources(
        "https://www.pilbaraminerals.com.au/ni43-101-pilgangoora-2025.pdf"
    )
    assert r.status == "ok"
    assert r.data["project_name"] == "Pilgangoora Lithium-Tantalum Project"
    assert r.data["indicated"]["ore_tonnage_mt"] == 213.0
    assert r.data["inferred"]["ore_tonnage_mt"] == 96.4


@pytest.mark.asyncio
async def test_extract_resources_not_found():
    r = await extract_resources("https://unknown.com/report.pdf")
    assert r.status == "error"


@pytest.mark.asyncio
async def test_extract_resources_empty_url():
    r = await extract_resources("")
    assert r.status == "error"


# ============================================================
# get_price
# ============================================================

@pytest.mark.asyncio
async def test_get_price_normal():
    r = await get_price("LME-COPPER")
    assert r.status == "ok"
    assert r.data["commodity"] == "LME-COPPER"
    assert r.data["price"] > 0


@pytest.mark.asyncio
async def test_get_price_with_date():
    r = await get_price("SHFE-LI", "2026-06-20")
    assert r.status == "ok"


@pytest.mark.asyncio
async def test_get_price_invalid_commodity():
    r = await get_price("INVALID-CODE")
    assert r.status == "error"


@pytest.mark.asyncio
async def test_get_price_future_date():
    r = await get_price("LME-COPPER", "2099-01-01")
    assert r.status == "error"


# ============================================================
# get_trend
# ============================================================

@pytest.mark.asyncio
async def test_get_trend_normal():
    r = await get_trend("SPODUMENE-SC6", days=30)
    assert r.status == "ok"
    assert len(r.data["prices"]) == 30
    assert "trend" in r.data
    assert r.data["trend"]["direction"] in ("up", "down", "stable")


@pytest.mark.asyncio
async def test_get_trend_invalid_days():
    r = await get_trend("LME-COPPER", days=0)
    assert r.status == "error"
    r = await get_trend("LME-COPPER", days=400)
    assert r.status == "error"


@pytest.mark.asyncio
async def test_get_trend_all_commodities():
    """确保所有商品代码都能正常查询."""
    from src.shared.models import COMMODITY_CODES
    for code in COMMODITY_CODES:
        r = await get_trend(code, days=7)
        assert r.status == "ok", f"get_trend({code}) failed: {r.error}"
        assert len(r.data["prices"]) == 7
