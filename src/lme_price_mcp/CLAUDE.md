# CLAUDE.md — lme-price-mcp 模块级上下文

> **本文件专供 Claude Code 在处理价格行情相关任务时使用。处理其他模块的任务时不应加载此上下文。**

---

## 模块定位

`lme-price-mcp` 提供金属/矿产价格查询与趋势分析能力，覆盖 LME、SHFE、上海钢联三大数据源。

## 技术栈

- **MCP 框架**: FastMCP ≥ 2.0
- **HTTP 客户端**: httpx (async)
- **数据计算**: numpy（趋势计算）
- **数据格式**: 返回结构化 `PricePoint` 模型

## 接口规范

### `get_price(commodity: str, date: str) -> dict`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `commodity` | str | 是 | 商品代码（见下方代码表） |
| `date` | str | 否 | 日期，格式 `YYYY-MM-DD`，默认今天 |

返回值:
```json
{
  "status": "ok",
  "data": {
    "commodity": "LME-COPPER",
    "date": "2026-06-24",
    "price": 9875.50,
    "currency": "USD",
    "unit": "per tonne",
    "change_pct": 1.25
  }
}
```

### `get_trend(commodity: str, days: int = 30) -> dict`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `commodity` | str | 是 | 商品代码 |
| `days` | int | 否 | 趋势天数，默认 30，最大 365 |

返回值:
```json
{
  "status": "ok",
  "data": {
    "commodity": "LME-COPPER",
    "prices": [
      {"date": "2026-05-25", "price": 9670.00},
      ...
      {"date": "2026-06-24", "price": 9875.50}
    ],
    "trend": {
      "direction": "up",
      "change_pct": 2.13,
      "volatility": "low",
      "high": 9950.00,
      "low": 9610.00
    }
  }
}
```

## 商品代码表

```
LME (伦敦金属交易所):
├── LME-COPPER    铜 (USD/tonne)
├── LME-ZINC      锌 (USD/tonne)
├── LME-NICKEL    镍 (USD/tonne)
├── LME-ALUMINUM  铝 (USD/tonne)
└── LME-LEAD      铅 (USD/tonne)

SHFE (上海期货交易所):
├── SHFE-CU        铜 (CNY/tonne)
├── SHFE-ZN        锌 (CNY/tonne)
└── SHFE-LI        碳酸锂 (CNY/tonne)

Mysteel (上海钢联):
├── MYSTEEL-FE62   铁矿石 62% Fe (USD/dmtu)
└── MYSTEEL-FE65   铁矿石 65% Fe (USD/dmtu)

其他:
├── SPODUMENE-SC6  锂辉石精矿 SC6 (USD/tonne)
└── COBALT-METAL   金属钴 (USD/lb)
```

## 趋势分析算法

```python
def calculate_trend(prices: list[PricePoint]) -> dict:
    """
    计算价格趋势：
    - direction: 'up' / 'down' / 'stable' (涨跌幅 < 1% 视为 stable)
    - change_pct: 首末两点的变化百分比
    - volatility: 标准差/均值的比值 → 'low' / 'medium' / 'high'
    - high / low: 期间最高/最低价
    """
```

## 编码规范

### 日期处理
- 统一使用 ISO 8601: `YYYY-MM-DD`
- 时区：价格数据不涉及时区，所有日期以数据源所在地时间为准
- 节假日处理：如果查询日期无交易，返回最近一个交易日价格，标注 `adjusted_date`

### 错误处理
```python
# ✅ 正确的错误处理
async def get_price(commodity: str, date: str | None = None) -> dict:
    if commodity not in COMMODITY_CODES:
        return {
            "status": "error",
            "error": f"Unknown commodity: {commodity}",
            "valid_codes": list(COMMODITY_CODES.keys())
        }
    try:
        price_data = await datasource.get_price(commodity, date)
        return {"status": "ok", "data": price_data}
    except DataSourceError as e:
        logger.error(f"[lme-price-mcp] get_price failed: {e}")
        return {"status": "error", "error": str(e)}
```

### 参数校验
- `commodity` 必须在 `COMMODITY_CODES` 中
- `date` 格式 `YYYY-MM-DD`，不能是未来日期
- `days` 范围 1-365

## 测试要求
- 每个 commodity 至少 1 个正常测试用例
- 覆盖：无效商品代码、未来日期、days 越界
- 测试文件：`tests/test_lme_price_mcp.py`
