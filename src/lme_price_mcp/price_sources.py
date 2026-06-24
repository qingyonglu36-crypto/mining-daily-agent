"""lme-price-mcp — 价格数据源 (Mock 实现).

覆盖 LME / SHFE / Mysteel 三大市场共 13 种商品代码。
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

from src.shared.models import PricePoint, TrendAnalysis, COMMODITY_CODES

logger = logging.getLogger(__name__)

# ============================================================
# Mock 价格基准 (2026-06-24 快照)
# ============================================================

_MOCK_BASE_PRICES: dict[str, float] = {
    # LME
    "LME-COPPER":    9875.50,
    "LME-ZINC":      2850.00,
    "LME-NICKEL":    16200.00,
    "LME-ALUMINUM":  2478.00,
    "LME-LEAD":      2120.00,
    # SHFE
    "SHFE-CU":       78500.00,
    "SHFE-ZN":       23800.00,
    "SHFE-LI":       108500.00,
    # Mysteel
    "MYSTEEL-FE62":  111.40,
    "MYSTEEL-FE65":  125.60,
    # 其他
    "SPODUMENE-SC6": 1480.00,
    "COBALT-METAL":  7.50,
}

_CURRENCY_MAP: dict[str, str] = {
    "LME-COPPER": "USD", "LME-ZINC": "USD", "LME-NICKEL": "USD",
    "LME-ALUMINUM": "USD", "LME-LEAD": "USD",
    "SHFE-CU": "CNY", "SHFE-ZN": "CNY", "SHFE-LI": "CNY",
    "MYSTEEL-FE62": "USD", "MYSTEEL-FE65": "USD",
    "SPODUMENE-SC6": "USD", "COBALT-METAL": "USD",
}

_UNIT_MAP: dict[str, str] = {
    "LME-COPPER": "per tonne", "LME-ZINC": "per tonne", "LME-NICKEL": "per tonne",
    "LME-ALUMINUM": "per tonne", "LME-LEAD": "per tonne",
    "SHFE-CU": "per tonne", "SHFE-ZN": "per tonne", "SHFE-LI": "per tonne",
    "MYSTEEL-FE62": "per dmtu", "MYSTEEL-FE65": "per dmtu",
    "SPODUMENE-SC6": "per tonne", "COBALT-METAL": "per lb",
}

# 每种商品的日波动率 (用于生成 mock 趋势)
_VOLATILITY: dict[str, float] = {
    "LME-COPPER": 0.008,   "LME-ZINC": 0.012,   "LME-NICKEL": 0.015,
    "LME-ALUMINUM": 0.007, "LME-LEAD": 0.010,
    "SHFE-CU": 0.007,      "SHFE-ZN": 0.011,    "SHFE-LI": 0.020,
    "MYSTEEL-FE62": 0.013, "MYSTEEL-FE65": 0.011,
    "SPODUMENE-SC6": 0.018, "COBALT-METAL": 0.025,
}

_TREND_DIRECTION: dict[str, str] = {
    "LME-COPPER": "up",    "LME-ZINC": "up",     "LME-NICKEL": "down",
    "LME-ALUMINUM": "up",  "LME-LEAD": "stable",
    "SHFE-CU": "up",       "SHFE-ZN": "up",      "SHFE-LI": "up",
    "MYSTEEL-FE62": "up",  "MYSTEEL-FE65": "up",
    "SPODUMENE-SC6": "up", "COBALT-METAL": "down",
}


def generate_mock_trend(commodity: str, days: int) -> list[PricePoint]:
    """基于基准价格 + 随机游走生成 mock 价格趋势。

    使用确定性 seed (hash of commodity+days) 保证可复现。
    """
    import hashlib
    import math

    base = _MOCK_BASE_PRICES[commodity]
    vol = _VOLATILITY[commodity]
    direction = _TREND_DIRECTION[commodity]
    currency = _CURRENCY_MAP[commodity]
    unit = _UNIT_MAP[commodity]

    # 确定性种子
    seed = int(hashlib.md5(f"{commodity}{days}".encode()).hexdigest()[:8], 16)
    # 简单 LCG
    def lcg():
        nonlocal seed
        seed = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
        return seed / 0xFFFFFFFF

    # 漂移项 (给趋势方向加权)
    drift_map = {"up": 0.001, "down": -0.001, "stable": 0.0}
    drift = drift_map[direction]

    prices = []
    current = base
    today = datetime.now()

    for i in range(days - 1, -1, -1):
        date = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        # 布朗运动: drift + vol * random
        if i < days - 1:
            shock = vol * (lcg() * 2 - 1 + drift * 10)
            current = current * (1 + shock)
        prices.append(PricePoint(
            commodity=commodity,
            date=date,
            price=round(current, 2),
            currency=currency,
            unit=unit,
            change_pct=0.0 if i == days - 1 else round((current - prices[-1].price) / prices[-1].price * 100, 2),
        ))

    return prices


def calculate_trend(prices: list[PricePoint]) -> TrendAnalysis:
    """从价格序列计算趋势分析。"""
    if not prices or len(prices) < 2:
        return TrendAnalysis(
            direction="stable", change_pct=0.0, volatility="low",
            high=prices[0].price if prices else 0, low=prices[0].price if prices else 0,
            period_days=len(prices),
        )

    import statistics

    values = [p.price for p in prices]
    first, last = values[0], values[-1]
    change_pct = round((last - first) / first * 100, 2)

    if abs(change_pct) <= 1:
        direction = "stable"
    elif change_pct > 0:
        direction = "up"
    else:
        direction = "down"

    # 波动率 = 标准差 / 均值
    mean = statistics.mean(values)
    stdev = statistics.stdev(values) if len(values) > 1 else 0.0
    cv = stdev / mean if mean else 0.0

    if cv < 0.02:
        volatility = "low"
    elif cv < 0.05:
        volatility = "medium"
    else:
        volatility = "high"

    return TrendAnalysis(
        direction=direction,
        change_pct=change_pct,
        volatility=volatility,
        high=round(max(values), 2),
        low=round(min(values), 2),
        period_days=len(prices),
    )
