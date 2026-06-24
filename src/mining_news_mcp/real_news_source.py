"""RealNewsSource — 从真实 RSS 源抓取矿业新闻.

抓取策略 (自动降级):
    1. httpx 直连 (快速)
    2. Playwright 浏览器绕 WAF (httpx 返回 403 时)

支持的源:
    - mining.com RSS: https://www.mining.com/feed

切换方式: DATA_SOURCE=real
"""

import logging
import re
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from src.shared.models import MCPToolResponse, NewsItem, Article

logger = logging.getLogger(__name__)

# ============================================================
# RSS 源配置
# ============================================================

RSS_FEEDS = [
    {
        "name": "mining.com",
        "url": "https://www.mining.com/feed",
        "timeout": 20.0,
        "waf_bypass": True,   # CloudFront WAF → Playwright fallback
        "enabled": False,      # mining.com CDN 拒绝中国 IP，默认关闭
    },
    {
        "name": "Google News - Mining",
        "url": "https://news.google.com/rss/search?q=mining+commodities+metals&hl=en-US&gl=US&ceid=US:en",
        "timeout": 15.0,
        "waf_bypass": False,
        "enabled": True,
    },
    {
        "name": "Google News - China Metals",
        "url": "https://news.google.com/rss/search?q=%E7%9F%BF%E4%B8%9A+%E9%87%91%E5%B1%9E+%E4%BB%B7%E6%A0%BC&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
        "timeout": 15.0,
        "waf_bypass": False,
        "enabled": True,
    },
]

ALLOWED_DOMAINS = [
    "mining.com", "www.mining.com",
    "reuters.com", "www.reuters.com",
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


async def _fetch_rss_httpx(client: httpx.AsyncClient, feed: dict) -> tuple[list[dict], bool]:
    """httpx 方式抓取 RSS，返回 (items, was_403)."""
    try:
        resp = await client.get(feed["url"], timeout=feed["timeout"])
        if resp.status_code == 403:
            return [], True
        if resp.status_code != 200:
            logger.warning("[real-news] %s returned %d", feed["name"], resp.status_code)
            return [], False

        soup = BeautifulSoup(resp.text, "xml")
        items = []
        for entry in soup.find_all("item")[:30]:
            title = (entry.find("title").text if entry.find("title") else "").strip()
            link = (entry.find("link").text if entry.find("link") else "").strip()
            pub_str = (entry.find("pubDate").text if entry.find("pubDate") else "").strip()
            desc = (entry.find("description").text if entry.find("description") else "").strip()

            if not title or not link:
                continue

            published_at = datetime.now()
            if pub_str:
                try:
                    from email.utils import parsedate_to_datetime
                    published_at = parsedate_to_datetime(pub_str)
                except Exception:
                    pass

            desc_clean = BeautifulSoup(desc, "html.parser").get_text()[:300] if desc else ""

            items.append({
                "title": title, "url": link, "source": feed["name"],
                "published_at": published_at, "summary": desc_clean, "full_text": "",
            })
        logger.info("[real-news] %s (httpx): %d items", feed["name"], len(items))
        return items, False
    except Exception as e:
        logger.error("[real-news] %s httpx error: %s", feed["name"], e)
        return [], False


async def _fetch_rss_playwright(feed: dict) -> list[dict]:
    """Playwright 浏览器方式抓取 RSS（绕过 Cloudflare WAF）."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        logger.error("[real-news] playwright not installed, cannot bypass WAF")
        return []

    items = []
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(feed["url"], wait_until="domcontentloaded", timeout=30000)
            content = await page.content()
            await browser.close()

            soup = BeautifulSoup(content, "xml")
            # 有时 RSS 在 <pre> 或纯文本中
            if not soup.find_all("item"):
                text = soup.get_text()
                # 尝试从原始 XML 文本解析
                soup = BeautifulSoup(text, "xml")

            for entry in soup.find_all("item")[:30]:
                title = (entry.find("title").text if entry.find("title") else "").strip()
                link = (entry.find("link").text if entry.find("link") else "").strip()
                if not title or not link:
                    continue
                pub_str = (entry.find("pubDate").text if entry.find("pubDate") else "")
                desc = (entry.find("description").text if entry.find("description") else "")
                published_at = datetime.now()
                if pub_str:
                    try:
                        from email.utils import parsedate_to_datetime
                        published_at = parsedate_to_datetime(pub_str.strip())
                    except Exception:
                        pass

                items.append({
                    "title": title, "url": link, "source": feed["name"],
                    "published_at": published_at,
                    "summary": BeautifulSoup(desc, "html.parser").get_text()[:300] if desc else "",
                    "full_text": "",
                })
        logger.info("[real-news] %s (playwright): %d items", feed["name"], len(items))
    except Exception as e:
        logger.error("[real-news] %s playwright error: %s", feed["name"], e)
    return items


async def _fetch_rss(client: httpx.AsyncClient, feed: dict) -> list[dict]:
    """智能抓取：httpx 优先，403 时自动 Playwright（仅 enabled 源）."""
    if not feed.get("enabled", True):
        return []
    items, was_403 = await _fetch_rss_httpx(client, feed)
    if was_403 and feed.get("waf_bypass"):
        logger.info("[real-news] %s WAF detected, falling back to Playwright...", feed["name"])
        return await _fetch_rss_playwright(feed)
    return items


async def search_news_real(query: str, days: int = 7) -> MCPToolResponse:
    """从真实 RSS 源搜索新闻.

    抓取 RSS → 关键词过滤 → 返回匹配结果.
    """
    query_lower = query.lower()
    cutoff = datetime.now() - timedelta(days=days)

    async with httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
        timeout=30.0,
    ) as client:
        all_items = []
        for feed in RSS_FEEDS:
            items = await _fetch_rss(client, feed)
            all_items.extend(items)

    # 关键词过滤
    results = []
    for item in all_items:
        if item["published_at"] < cutoff:
            continue
        text = f"{item['title'].lower()} {item['summary'].lower()}"
        terms = query_lower.split()
        if any(term in text for term in terms):
            results.append(NewsItem(
                title=item["title"],
                url=item["url"],
                source=item["source"],
                published_at=item["published_at"],
                summary=item["summary"],
            ).model_dump(mode="json"))

    # 按时间倒序
    results.sort(key=lambda x: x.get("published_at", ""), reverse=True)

    return MCPToolResponse.ok({
        "results": results,
        "total": len(results),
        "query": query,
        "days": days,
    })


async def fetch_article_real(url: str) -> MCPToolResponse:
    """抓取单篇文章全文."""
    # URL 白名单
    domain = urlparse(url).netloc
    if domain not in ALLOWED_DOMAINS:
        return MCPToolResponse.fail(f"domain '{domain}' not in allowlist")

    try:
        async with httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
            timeout=20.0,
        ) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                return MCPToolResponse.fail(f"HTTP {resp.status_code}")

            soup = BeautifulSoup(resp.text, "html.parser")

            # 提取正文
            title = ""
            if soup.find("title"):
                title = soup.find("title").get_text(strip=True)

            # mining.com 正文通常在 article-content 或 .entry-content 中
            content_div = (
                soup.find("div", class_="article-content")
                or soup.find("div", class_="entry-content")
                or soup.find("article")
                or soup.find("main")
            )

            full_text = ""
            if content_div:
                paragraphs = content_div.find_all("p")
                full_text = "\n".join(p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True))
            else:
                full_text = soup.get_text()[:2000]

            # 提取标签
            tags = []
            tag_links = soup.find_all("a", rel="tag")
            for t in tag_links:
                tags.append(t.get_text(strip=True))

            return MCPToolResponse.ok(Article(
                title=title,
                url=url,
                source=domain,
                summary=full_text[:300],
                full_text=full_text[:3000],
                tags=tags,
                related_companies=[],
            ).model_dump(mode="json"))

    except httpx.TimeoutException:
        return MCPToolResponse.fail("fetch timeout")
    except Exception as e:
        logger.error("[real-news] fetch_article error: %s", e)
        return MCPToolResponse.fail(str(e))
