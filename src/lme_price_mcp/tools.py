"""lme-price-mcp — Tool 实现: get_price, get_trend."""

import logging
from datetime import datetime, date

from src.shared.models import MCPToolResponse, COMMODITY_CODES
from src.lme_price_mcp.price_sources import (
    _MOCK_BASE_PRICES, _CURRENCY_MAP, _UNIT_MAP,
    generate_mock_trend, calculate_trend,
)

logger = logging.getLogger(__name__)


def _validate_date(date_str: str) -> str | None:
    """校验日期格式 YYYY-MM-DD，不能是未来日期。"""
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
        if d > date.today():
            return "date cannot be in the future"
    except ValueError:
        return "date must be YYYY-MM-DD format"
    return None


def _validate_commodity(commodity: str) -> str | None:
    """校验商品代码。"""
    if commodity not in COMMODITY_CODES:
        return f"unknown commodity: {commodity}. Valid codes: {list(COMMODITY_CODES.keys())}"
    return None


async def get_price(commodity: str, date_str: str = "") -> MCPToolResponse:
    """查询指定商品在指定日期的价格。

    Args:
        commodity: 商品代码，如 'LME-COPPER', 'SHFE-LI'
        date_str: 日期 YYYY-MM-DD，默认今天
    """
    logger.info("[lme-price-mcp] get_price(commodity=%s, date=%s)", commodity, date_str)

    if err := _validate_commodity(commodity):
        return MCPToolResponse.fail(err)

    target_date = date_str or date.today().strftime("%Y-%m-%d")
    if err := _validate_date(target_date):
        return MCPToolResponse.fail(err)

    try:
        # Mock: 生成趋势数据并返回目标日期的价格
        days = (date.today() - datetime.strptime(target_date, "%Y-%m-%d").date()).days + 1
        days = max(days, 1)
        trend = generate_mock_trend(commodity, days=days)
        point = trend[-1]  # 最新一天

        return MCPToolResponse.ok(point.model_dump(mode="json"))
    except Exception as e:
        logger.error("[lme-price-mcp] get_price failed: %s", e)
        return MCPToolResponse.fail(str(e))


async def get_trend(commodity: str, days: int = 30) -> MCPToolResponse:
    """查询指定商品近 N 天的价格趋势。

    Args:
        commodity: 商品代码
        days: 趋势天数，默认 30，范围 1-365
    """
    logger.info("[lme-price-mcp] get_trend(commodity=%s, days=%d)", commodity, days)

    if err := _validate_commodity(commodity):
        return MCPToolResponse.fail(err)
    if days < 1 or days > 365:
        return MCPToolResponse.fail("days must be between 1 and 365")

    try:
        prices = generate_mock_trend(commodity, days=days)
        trend = calculate_trend(prices)

        return MCPToolResponse.ok({
            "commodity": commodity,
            "prices": [p.model_dump(mode="json") for p in prices],
            "trend": trend.model_dump(mode="json"),
        })
    except Exception as e:
        logger.error("[lme-price-mcp] get_trend failed: %s", e)
        return MCPToolResponse.fail(str(e))
