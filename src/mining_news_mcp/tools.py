"""mining-news-mcp — Tool 实现: search_news, fetch_article.

数据源切换:
    DATA_SOURCE=mock  → 本地 Mock 数据 (默认)
    DATA_SOURCE=real  → mining.com RSS 真实爬取
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Optional

from src.shared.models import MCPToolResponse, NewsItem, Article

_DATA_SOURCE = os.getenv("DATA_SOURCE", "mock")

logger = logging.getLogger(__name__)

# ============================================================
# Mock 新闻数据 (30+ 条)
# ============================================================

_MOCK_NEWS: list[dict] = [
    {
        "title": "Pilbara Minerals reports Q2 spodumene output 182kt, up 12% QoQ",
        "url": "https://www.mining.com/pilbara-minerals-q2-output-2026",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=1),
        "summary": "Pilbara Minerals 公布 Q2 锂精矿产量 18.2 万吨，环比增长 12%，销量 16.8 万吨。",
        "full_text": "Pilbara Minerals (ASX: PLS) reported Q2 CY2026 spodumene concentrate production of 182,000 tonnes at its Pilgangoora operation in Western Australia, up 12% quarter-on-quarter. Sales volumes reached 168,000 tonnes. The company maintained its FY2026 production guidance of 700,000-740,000 tonnes.",
        "tags": ["lithium", "Pilbara", "production"],
        "related_companies": ["Pilbara Minerals"],
    },
    {
        "title": "Australia approves Pilgangoora expansion to 1Mtpa",
        "url": "https://www.mining.com/australia-pilgangoora-expansion-2026",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=3),
        "summary": "澳大利亚政府批准 Pilgangoora 矿区扩建至年产 100 万吨锂精矿。",
        "full_text": "The Australian government has granted environmental approval for the Pilgangoora expansion project, clearing the way for Pilbara Minerals to increase production capacity to 1 million tonnes per annum of spodumene concentrate. The approval includes conditions on water management and biodiversity offsets.",
        "tags": ["lithium", "Australia", "permitting"],
        "related_companies": ["Pilbara Minerals"],
    },
    {
        "title": "China lithium carbonate prices stabilize as downstream restocking picks up",
        "url": "https://www.reuters.com/commodities/china-lithium-carbonate-2026-06",
        "source": "reuters.com",
        "published_at": datetime.now() - timedelta(days=2),
        "summary": "中国电池级碳酸锂价格企稳在 10.85 万元/吨，下游补库需求回升。",
        "full_text": "Battery-grade lithium carbonate prices in China stabilized at CNY 108,500/tonne this week, as cathode producers began restocking ahead of Q3 production plans. Spot spodumene concentrate (SC6 CIF China) traded at $1,480/tonne, up $45 week-on-week.",
        "tags": ["lithium", "China", "prices"],
        "related_companies": ["Ganfeng Lithium", "Tianqi Lithium"],
    },
    {
        "title": "Chile copper output fell 6.5% YoY in May amid grade decline",
        "url": "https://www.mining.com/chile-copper-output-may-2026",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=3),
        "summary": "智利 5 月铜产量同比下降 6.5%，矿石品位持续下降。",
        "full_text": "Chile produced 438,000 tonnes of copper in May 2026, down 6.5% year-on-year, as ore grades at aging mines continued to decline. Codelco's output fell 8.2% while BHP's Escondida maintained flat production. The Chilean Copper Commission (Cochilco) revised its 2026 forecast downward to 5.38 million tonnes.",
        "tags": ["copper", "Chile", "production"],
        "related_companies": ["Codelco", "BHP"],
    },
    {
        "title": "LME copper hits 3-week high on China stimulus hopes",
        "url": "https://www.reuters.com/markets/lme-copper-3-week-high-2026",
        "source": "reuters.com",
        "published_at": datetime.now() - timedelta(days=1),
        "summary": "中国刺激预期推动 LME 铜价触及三周新高 $9,875/t。",
        "full_text": "LME three-month copper rose 2.1% to $9,875/tonne on Tuesday, hitting a three-week high, as investors bet on additional stimulus measures from China to support its property sector. Inventories in LME-registered warehouses fell 1,850 tonnes to 156,200 tonnes.",
        "tags": ["copper", "LME", "prices"],
        "related_companies": [],
    },
    {
        "title": "Zinc market faces 120kt deficit in 2026 — ILZSG",
        "url": "https://www.mining.com/zinc-deficit-2026-ilzsg",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=5),
        "summary": "ILZSG 预测 2026 年全球锌市场短缺 12 万吨，精矿供应紧张。",
        "full_text": "The International Lead and Zinc Study Group (ILZSG) forecasts a 120,000-tonne deficit in the refined zinc market for 2026, driven by concentrate shortages following mine closures in Australia and Ireland. Zinc treatment charges have fallen to near-zero levels, squeezing smelter margins.",
        "tags": ["zinc", "market", "deficit"],
        "related_companies": ["Glencore", "Nyrstar"],
    },
    {
        "title": "Congo cobalt export ban partially lifted for select producers",
        "url": "https://www.reuters.com/commodities/congo-cobalt-export-ban-2026",
        "source": "reuters.com",
        "published_at": datetime.now() - timedelta(days=4),
        "summary": "刚果（金）部分解除钴出口禁令，大型生产商获豁免。",
        "full_text": "The Democratic Republic of Congo has partially lifted its cobalt export suspension, granting exemptions to major producers including CMOC Group and Glencore. The ban, imposed in February 2026 to support prices, had failed to meaningfully impact the oversupplied market. Cobalt hydroxide prices remain at $7.50/lb.",
        "tags": ["cobalt", "Congo", "policy"],
        "related_companies": ["CMOC", "Glencore"],
    },
    {
        "title": "Australia tightens FIRB scrutiny on critical minerals investments",
        "url": "https://www.mining.com/australia-firb-critical-minerals-2026",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=6),
        "summary": "澳大利亚 FIRB 加强对关键矿产领域外资投资的审查力度。",
        "full_text": "Australia's Foreign Investment Review Board (FIRB) announced stricter screening criteria for foreign investments in critical minerals projects, citing national security concerns. The new guidelines require mandatory notification for any acquisition exceeding 10% in lithium, rare earths, and graphite projects, down from the previous 20% threshold.",
        "tags": ["Australia", "policy", "critical minerals", "FIRB"],
        "related_companies": [],
    },
    {
        "title": "Nickel price recovery stalls as Indonesian supply surge continues",
        "url": "https://www.mining.com/nickel-price-indonesia-supply-2026",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=2),
        "summary": "印尼镍供应持续过剩，镍价复苏遇阻，LME 镍徘徊在 $16,200/t。",
        "full_text": "Nickel prices have struggled to sustain a recovery above $16,500/tonne as Indonesia's nickel pig iron (NPI) and matte production continues to expand. Indonesia's nickel output is forecast to reach 2.1 million tonnes in 2026, accounting for 56% of global supply. LME three-month nickel last traded at $16,200/tonne.",
        "tags": ["nickel", "Indonesia", "supply"],
        "related_companies": ["Tsingshan", "Harita Nickel"],
    },
    {
        "title": "Iron ore rebounds above $110 as China steel margins improve",
        "url": "https://www.reuters.com/markets/iron-ore-china-steel-2026",
        "source": "reuters.com",
        "published_at": datetime.now() - timedelta(days=1),
        "summary": "中国钢厂利润改善，铁矿石价格反弹至 $110/t 以上。",
        "full_text": "Iron ore futures on the Singapore Exchange rebounded above $110/tonne as Chinese steel mills reported improving margins following a round of production cuts. The benchmark 62% Fe fines index rose $3.20 to $111.40/tonne. Mysteel data showed total steel inventories at major Chinese warehouses fell 1.2% week-on-week.",
        "tags": ["iron ore", "China", "steel"],
        "related_companies": ["Rio Tinto", "BHP", "Vale"],
    },
    {
        "title": "Rare earths: Lynas reports record NdPr production at Mt Weld",
        "url": "https://www.mining.com/lynas-ndpr-record-mt-weld-2026",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=4),
        "summary": "Lynas 报告 Mt Weld 矿钕镨产量创纪录，稀土供应多元化加速。",
        "full_text": "Lynas Rare Earths reported record neodymium-praseodymium (NdPr) production of 1,850 tonnes in Q2 2026 from its Mt Weld operation in Western Australia. The Kalgoorlie processing facility is ramping up toward its 7,500 tpa NdPr nameplate capacity. NdPr oxide prices stabilized at $68/kg.",
        "tags": ["rare earths", "NdPr", "Australia"],
        "related_companies": ["Lynas Rare Earths"],
    },
    {
        "title": "Barrick reports 15% increase in gold reserves at Pueblo Viejo",
        "url": "https://www.mining.com/barrick-gold-reserves-pueblo-viejo-2026",
        "source": "mining.com",
        "published_at": datetime.now() - timedelta(days=7),
        "summary": "Barrick 公布 Pueblo Viejo 金矿储量增加 15%，黄金价格高位支撑勘探投入。",
        "full_text": "Barrick Gold reported a 15% increase in proven and probable gold reserves at its Pueblo Viejo mine in the Dominican Republic, bringing total reserves to 12.4 million ounces. The increase was driven by successful infill drilling and higher gold price assumptions of $1,750/oz for reserve calculations.",
        "tags": ["gold", "reserves", "Barrick"],
        "related_companies": ["Barrick Gold", "Newmont"],
    },
]

# ============================================================
# Tool 实现
# ============================================================

_ALLOWED_DOMAINS = [
    "mining.com", "www.mining.com",
    "spglobal.com", "www.spglobal.com",
    "reuters.com", "www.reuters.com",
    "smm.cn", "news.smm.cn",
]


def _validate_query(query: str) -> Optional[str]:
    """校验搜索关键词，返回错误信息或 None。"""
    if not query or not query.strip():
        return "query is required"
    if len(query) > 200:
        return "query too long (max 200 chars)"
    return None


def _validate_days(days: int) -> Optional[str]:
    """校验 days 参数，返回错误信息或 None。"""
    if days < 1 or days > 90:
        return "days must be between 1 and 90"
    return None


def _validate_url(url: str) -> Optional[str]:
    """校验 URL 是否在白名单中，返回错误信息或 None。"""
    if not url.startswith(("http://", "https://")):
        return "invalid URL scheme"
    try:
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
        if domain not in _ALLOWED_DOMAINS:
            return f"domain '{domain}' not in allowlist"
    except Exception:
        return "invalid URL format"
    return None


async def search_news(query: str, days: int = 7) -> MCPToolResponse:
    """搜索矿业新闻。

    Args:
        query: 搜索关键词，如 'Pilbara lithium', 'copper Chile'
        days: 搜索最近 N 天，默认 7，范围 1-90
    """
    logger.info("[mining-news-mcp] search_news(query=%r, days=%d, source=%s)", query, days, _DATA_SOURCE)

    if err := _validate_query(query):
        return MCPToolResponse.fail(err)
    if err := _validate_days(days):
        return MCPToolResponse.fail(err)

    # Real 模式: 从 RSS 抓取
    if _DATA_SOURCE == "real":
        try:
            from src.mining_news_mcp.real_news_source import search_news_real
            return await search_news_real(query, days)
        except ImportError as e:
            logger.error("[mining-news-mcp] real source import failed: %s", e)
            return MCPToolResponse.fail(f"real source unavailable: {e}")

    # Mock 模式
    try:
        cutoff = datetime.now() - timedelta(days=days)
        query_lower = query.lower()
        results = []
        for item in _MOCK_NEWS:
            if item["published_at"] < cutoff:
                continue
            # 多词匹配: 每个 query 词命中任意字段即匹配
            title_lower = item["title"].lower()
            summary_lower = item["summary"].lower()
            tags_joined = " ".join(item.get("tags", [])).lower()
            full_text = f"{title_lower} {summary_lower} {tags_joined}"
            terms = query_lower.split()
            if any(term in full_text for term in terms):
                results.append(NewsItem(
                    title=item["title"],
                    url=item["url"],
                    source=item["source"],
                    published_at=item["published_at"],
                    summary=item["summary"],
                ).model_dump(mode="json"))

        return MCPToolResponse.ok({
            "results": results,
            "total": len(results),
            "query": query,
            "days": days,
        })
    except Exception as e:
        logger.error("[mining-news-mcp] search_news failed: %s", e)
        return MCPToolResponse.fail(str(e))


async def fetch_article(url: str) -> MCPToolResponse:
    """抓取新闻文章全文。

    Args:
        url: 文章 URL，必须来自白名单域名
    """
    logger.info("[mining-news-mcp] fetch_article(url=%s, source=%s)", url, _DATA_SOURCE)

    if err := _validate_url(url):
        return MCPToolResponse.fail(err)

    # Real 模式
    if _DATA_SOURCE == "real":
        try:
            from src.mining_news_mcp.real_news_source import fetch_article_real
            return await fetch_article_real(url)
        except ImportError as e:
            return MCPToolResponse.fail(f"real source unavailable: {e}")

    # Mock 模式
    try:
        for item in _MOCK_NEWS:
            if item["url"] == url:
                article = Article(
                    title=item["title"],
                    url=item["url"],
                    source=item["source"],
                    published_at=item["published_at"],
                    summary=item["summary"],
                    full_text=item["full_text"],
                    tags=item.get("tags", []),
                    related_companies=item.get("related_companies", []),
                ).model_dump(mode="json")
                return MCPToolResponse.ok(article)

        return MCPToolResponse.fail(f"article not found: {url}")
    except Exception as e:
        logger.error("[mining-news-mcp] fetch_article failed: %s", e)
        return MCPToolResponse.fail(str(e))
