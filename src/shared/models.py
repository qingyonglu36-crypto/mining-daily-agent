"""共享 Pydantic 数据模型 — 所有 MCP Server 和 Agent 的统一接口契约."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


# ============================================================
# 通用响应
# ============================================================

class MCPToolResponse(BaseModel):
    """MCP Tool 统一返回格式"""
    status: str = Field(..., pattern="^(ok|error)$")
    data: Optional[dict] = None
    error: Optional[str] = None

    @classmethod
    def ok(cls, data: dict) -> "MCPToolResponse":
        return cls(status="ok", data=data)

    @classmethod
    def fail(cls, error: str) -> "MCPToolResponse":
        return cls(status="error", error=error)


# ============================================================
# mining-news-mcp
# ============================================================

class NewsItem(BaseModel):
    """新闻条目"""
    title: str
    url: HttpUrl
    source: str            # mining.com / spglobal / reuters
    published_at: datetime
    summary: str = ""


class Article(NewsItem):
    """完整文章（含全文）"""
    full_text: str
    tags: list[str] = Field(default_factory=list)
    related_companies: list[str] = Field(default_factory=list)
    fetched_at: datetime = Field(default_factory=datetime.now)


class NewsSearchResult(BaseModel):
    """新闻搜索结果"""
    results: list[NewsItem]
    total: int
    query: str
    days: int


# ============================================================
# mineral-pdf-mcp
# ============================================================

class ResourceEstimate(BaseModel):
    """资源量估算（Indicated 或 Inferred）"""
    ore_tonnage_mt: float                              # 矿石量 (百万吨)
    grade: float                                       # 品位
    grade_unit: str = ""                               # 如 "% Li₂O", "g/t Au"
    metal_content: Optional[float] = None               # 金属量
    metal_unit: Optional[str] = None                    # 如 "oz", "t"


class ResourceReport(BaseModel):
    """NI 43-101 资源报告"""
    project_name: str
    report_date: str           # YYYY-MM-DD
    indicated: ResourceEstimate
    inferred: ResourceEstimate
    source_url: HttpUrl
    needs_human_review: bool = False   # 解析失败时标记


# ============================================================
# lme-price-mcp
# ============================================================

class PricePoint(BaseModel):
    """单个价格数据点"""
    commodity: str          # 如 "LME-COPPER"
    date: str               # YYYY-MM-DD
    price: float
    currency: str           # "USD" | "CNY"
    unit: str               # "per tonne" | "per lb"
    change_pct: float = 0.0


class TrendAnalysis(BaseModel):
    """价格趋势分析"""
    direction: str          # "up" | "down" | "stable"
    change_pct: float
    volatility: str         # "low" | "medium" | "high"
    high: float
    low: float
    period_days: int


class PriceTrendResult(BaseModel):
    """价格趋势完整结果"""
    commodity: str
    prices: list[PricePoint]
    trend: TrendAnalysis


# ============================================================
# Commodity 代码常量
# ============================================================

COMMODITY_CODES: dict[str, str] = {
    # LME
    "LME-COPPER":    "铜 (USD/tonne)",
    "LME-ZINC":      "锌 (USD/tonne)",
    "LME-NICKEL":    "镍 (USD/tonne)",
    "LME-ALUMINUM":  "铝 (USD/tonne)",
    "LME-LEAD":      "铅 (USD/tonne)",
    # SHFE
    "SHFE-CU":       "铜 (CNY/tonne)",
    "SHFE-ZN":       "锌 (CNY/tonne)",
    "SHFE-LI":       "碳酸锂 (CNY/tonne)",
    # Mysteel
    "MYSTEEL-FE62":  "铁矿石 62% Fe (USD/dmtu)",
    "MYSTEEL-FE65":  "铁矿石 65% Fe (USD/dmtu)",
    # 其他
    "SPODUMENE-SC6": "锂辉石精矿 SC6 (USD/tonne)",
    "COBALT-METAL":  "金属钴 (USD/lb)",
}
