# CLAUDE.md — mineral-pdf-mcp 模块级上下文

> **本文件专供 Claude Code 在处理 PDF 储量解析相关任务时使用。处理其他模块的任务时不应加载此上下文。**

---

## 模块定位

`mineral-pdf-mcp` 负责解析 NI 43-101 矿权报告 PDF，自动抽取 Indicated Resources 和 Inferred Resources 储量数据。

## 技术栈

- **MCP 框架**: FastMCP ≥ 2.0
- **PDF 解析**: pdfplumber ≥ 0.10（主力）+ pdfminer.six（辅助）
- **表格抽取**: pdfplumber 的 `extract_table()` + 可选 LLM 辅助
- **数据格式**: 返回结构化 `ResourceReport` 模型

## 接口规范

### `extract_resources(pdf_url: str) -> dict`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `pdf_url` | str | 是 | NI 43-101 报告的 PDF URL |

返回值:
```json
{
  "status": "ok",
  "data": {
    "project_name": "Pilgangoora Lithium-Tantalum Project",
    "report_date": "2024-12-31",
    "indicated": {
      "ore_tonnage_mt": 213.0,
      "grade": 1.18,
      "grade_unit": "% Li₂O",
      "metal_content": null,
      "metal_unit": null
    },
    "inferred": {
      "ore_tonnage_mt": 96.4,
      "grade": 1.05,
      "grade_unit": "% Li₂O",
      "metal_content": null,
      "metal_unit": null
    },
    "source_url": "https://..."
  }
}
```

## NI 43-101 解析规则

### 目标表格特征
NI 43-101 报告中储量表格常见的列结构：
```
Category | Tonnage (Mt) | Grade | Metal Content
Indicated | 213.0 | 1.18% Li₂O | —
Inferred  | 96.4  | 1.05% Li₂O | —
```

### 关键词匹配
扫描 PDF 页面时，匹配以下关键词定位储量表格：
- `Mineral Resource Estimate`
- `Indicated Resources` / `Inferred Resources`
- `Measured & Indicated`
- `Tonnage` / `Grade` / `Ounces` / `Tonnes`

### 单位规范
| 矿产类型 | 品位单位 | 金属量单位 |
|---------|---------|-----------|
| 金 (Au) | g/t | oz |
| 铜 (Cu) | % | t |
| 锂 (Li₂O) | % | —（通常只报告品位） |
| 铁矿石 (Fe) | % | Mt |

### 容错策略
1. **表格定位失败** → 尝试 LLM 辅助抽取（备用方案）
2. **单列识别失败** → 标注 `null`，不硬编伪造数据
3. **单位不明确** → 标注 `"unit": "unknown"`，触发人工审核标记

## 编码规范

### PDF 解析流程
```python
async def extract_resources(pdf_url: str) -> dict:
    """标准解析流程：下载 → 打开 → 定位表格 → 抽取 → 结构化"""
    try:
        pdf_path = await download_pdf(pdf_url)
        tables = extract_tables(pdf_path)
        resource_table = locate_resource_table(tables)
        result = parse_resource_estimate(resource_table)
        validate_result(result)  # 校验数据合理性
        return {"status": "ok", "data": result}
    except ExtractionError as e:
        logger.warning(f"[mineral-pdf-mcp] extraction failed: {e}")
        return {"status": "error", "error": str(e), "needs_human_review": True}
```

### 数据校验
- 矿石量范围: 0.01 - 100000 Mt
- 品位范围: 0.001 - 99 (%)
- 金属量范围: 0.001 - 100000 (oz 或 t)
- 如果 extracted ≠ ground truth ±5%，视为抽取失败

## 测试要求
- 使用项目提供的 3 份 NI 43-101 样本 PDF
- 对比 ground truth JSON 计算字段级 accuracy
- 测试文件：`tests/test_mineral_pdf_mcp.py`
