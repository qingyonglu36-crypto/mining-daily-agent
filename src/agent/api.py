"""矿权日报 Agent — FastAPI 接口.

启动:
    python -m src.agent.api
    uvicorn src.agent.api:app --host 0.0.0.0 --port 8080
"""

from datetime import date
from typing import Optional

from dotenv import load_dotenv
from pathlib import Path
_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.agent.graph import build_graph

app = FastAPI(
    title="矿权日报 Agent API",
    description="基于 MCP 协议的多源矿业数据聚合日报生成服务",
    version="0.1.0",
)


# ============================================================
# 请求模型
# ============================================================

class DailyBriefRequest(BaseModel):
    query: str = Field(
        default="给我生成一份关于 Pilbara 锂矿的今日简报",
        description="自然语言查询，支持中英文",
        examples=[
            "给我生成一份关于 Pilbara 锂矿的今日简报",
            "生成一份关于刚果钴矿的近 7 天简报",
            "Chile copper mine daily report for the last 7 days",
        ],
    )


# ============================================================
# 响应模型
# ============================================================

class NewsItemResponse(BaseModel):
    title: str = Field(..., description="新闻标题")
    url: str = Field("", description="新闻链接")
    source: str = Field("", description="来源 (mining.com / reuters.com)")
    published_at: str = Field("", description="发布时间")
    summary: str = Field("", description="摘要")

class ResourceEstimateResponse(BaseModel):
    ore_tonnage_mt: float = Field(..., description="矿石量 (百万吨)")
    grade: float = Field(..., description="品位")
    grade_unit: str = Field("", description="品位单位 (% Li₂O / g/t Au)")

class ResourceReportResponse(BaseModel):
    project_name: str = Field("", description="项目名称")
    report_date: str = Field("", description="报告日期")
    indicated: Optional[ResourceEstimateResponse] = None
    inferred: Optional[ResourceEstimateResponse] = None
    needs_human_review: bool = False

class TrendResponse(BaseModel):
    direction: str = Field(..., description="趋势方向 (up/down/stable)")
    change_pct: float = Field(..., description="涨跌幅 (%)")
    volatility: str = Field(..., description="波动率等级 (low/medium/high)")
    high: float = Field(..., description="周期最高价")
    low: float = Field(..., description="周期最低价")

class PricePointResponse(BaseModel):
    commodity: str = Field(..., description="商品代码")
    date: str = Field(..., description="日期")
    price: float = Field(..., description="价格")
    currency: str = Field(..., description="货币 (USD/CNY)")
    unit: str = Field(..., description="单位 (per tonne / per lb)")
    change_pct: float = Field(0.0, description="日涨跌幅 (%)")

class RiskItemResponse(BaseModel):
    category: str = Field(..., description="风险类别")
    level: str = Field(..., description="风险等级 (high/medium/low)")
    description: str = Field(..., description="风险描述")

class DailyBriefResponse(BaseModel):
    entity: str = Field(..., description="矿产名")
    date: str = Field(..., description="日报日期")
    region: str = Field(..., description="区域")
    markdown: str = Field(..., description="Markdown 格式完整日报")
    news: list[NewsItemResponse] = Field(default_factory=list, description="新闻列表")
    resources: Optional[ResourceReportResponse] = Field(None, description="储量数据")
    prices: list[PricePointResponse] = Field(default_factory=list, description="价格数据（最近7条）")
    trend: Optional[TrendResponse] = Field(None, description="价格趋势")
    risks: list[RiskItemResponse] = Field(default_factory=list, description="风险提示列表")
    sources: list[str] = Field(default_factory=list, description="引用源链接")


# ============================================================
# API 端点
# ============================================================

@app.post("/api/brief", response_model=DailyBriefResponse)
async def generate_brief(request: DailyBriefRequest):
    """生成矿权日报。

    输入自然语言查询（如 "Pilbara 锂矿今日简报"），
    返回结构化日报（Markdown + JSON 结构化字段）。
    """
    graph = build_graph()

    initial_state = {
        "user_query": request.query,
        "entity": "",
        "commodity_code": "",
        "region": "",
        "time_range_days": 7,
        "pdf_hint": "",
        "news_results": [],
        "resource_report": None,
        "price_trend": None,
        "merged_context": {},
        "brief_markdown": "",
        "final_output": "",
        "sources": [],
        "errors": [],
    }

    try:
        result = await graph.ainvoke(initial_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {e}")

    ctx = result.get("merged_context", {})

    # 解析结构化字段
    entity = ctx.get("entity", "Unknown")
    today = date.today().strftime("%Y-%m-%d")
    region = ctx.get("region", "Global")

    # 新闻
    news = []
    for item in ctx.get("news", []):
        news.append(NewsItemResponse(
            title=item.get("title", ""),
            url=item.get("url", ""),
            source=item.get("source", ""),
            published_at=str(item.get("published_at", "")),
            summary=item.get("summary", ""),
        ))

    # 储量
    resource_data = ctx.get("resource")
    resources = None
    if resource_data:
        ind = resource_data.get("indicated")
        inf = resource_data.get("inferred")
        resources = ResourceReportResponse(
            project_name=resource_data.get("project_name", ""),
            report_date=resource_data.get("report_date", ""),
            indicated=ResourceEstimateResponse(
                ore_tonnage_mt=ind.get("ore_tonnage_mt", 0),
                grade=ind.get("grade", 0),
                grade_unit=ind.get("grade_unit", ""),
            ) if ind else None,
            inferred=ResourceEstimateResponse(
                ore_tonnage_mt=inf.get("ore_tonnage_mt", 0),
                grade=inf.get("grade", 0),
                grade_unit=inf.get("grade_unit", ""),
            ) if inf else None,
            needs_human_review=resource_data.get("needs_human_review", False),
        )

    # 价格
    price_data = ctx.get("price")
    prices = []
    trend = None
    if price_data:
        for p in price_data.get("prices", [])[-7:]:
            prices.append(PricePointResponse(
                commodity=p.get("commodity", ""),
                date=p.get("date", ""),
                price=p.get("price", 0),
                currency=p.get("currency", ""),
                unit=p.get("unit", ""),
            ))
        t = price_data.get("trend")
        if t:
            trend = TrendResponse(
                direction=t.get("direction", "stable"),
                change_pct=t.get("change_pct", 0),
                volatility=t.get("volatility", "low"),
                high=t.get("high", 0),
                low=t.get("low", 0),
            )

    # 风险检测
    risks = _detect_risks(ctx)

    return DailyBriefResponse(
        entity=entity,
        date=today,
        region=region,
        markdown=result.get("final_output", ""),
        news=news,
        resources=resources,
        prices=prices,
        trend=trend,
        risks=risks,
        sources=result.get("sources", []),
    )


@app.get("/api/health")
async def health():
    """健康检查."""
    return {"status": "ok", "service": "mining-daily-agent"}


# ============================================================
# 风险检测
# ============================================================

def _detect_risks(ctx: dict) -> list[RiskItemResponse]:
    risks = []

    price = ctx.get("price")
    if price:
        t = price.get("trend", {})
        change = abs(t.get("change_pct", 0))
        if change >= 15:
            risks.append(RiskItemResponse(
                category="价格波动", level="high",
                description=f"30日涨跌幅 {change:.1f}%，超过 15% 阈值",
            ))
        elif change >= 5:
            risks.append(RiskItemResponse(
                category="价格波动", level="medium",
                description=f"30日涨跌幅 {change:.1f}%，需要关注",
            ))

    resource = ctx.get("resource")
    if resource:
        ind = resource.get("indicated", {})
        inf = resource.get("inferred", {})
        if ind and inf:
            ind_t = ind.get("ore_tonnage_mt", 0)
            inf_t = inf.get("ore_tonnage_mt", 0)
            total = ind_t + inf_t
            if total > 0 and (inf_t / total) > 0.5:
                risks.append(RiskItemResponse(
                    category="储量置信度", level="medium",
                    description=f"Inferred 占比 {inf_t/total*100:.1f}%，超过 50%",
                ))
        if resource.get("needs_human_review"):
            risks.append(RiskItemResponse(
                category="数据质量", level="high",
                description="PDF 解析结果标记为待人工审核",
            ))

    errors = ctx.get("errors", [])
    if errors:
        risks.append(RiskItemResponse(
            category="数据缺失", level="high",
            description="; ".join(errors) if errors else "部分数据源不可用",
        ))

    if not risks:
        risks.append(RiskItemResponse(
            category="综合", level="low",
            description="未检测到显著风险",
        ))

    return risks


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
