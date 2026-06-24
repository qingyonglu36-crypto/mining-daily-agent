"""mineral-pdf-mcp — NI 43-101 PDF 解析逻辑.

设计为两阶段：
1. pdfplumber 表格抽取 (主力)
2. LLM 辅助抽取 (pdfplumber 失败时的备用)

当前阶段使用 mock 报告数据，结构完全对齐真实 NI 43-101 报告格式。
"""

import logging
from datetime import datetime
from typing import Optional

from src.shared.models import ResourceReport, ResourceEstimate

logger = logging.getLogger(__name__)

# ============================================================
# Mock NI 43-101 报告数据库
# ============================================================

_MOCK_REPORTS: dict[str, ResourceReport] = {
    "https://www.pilbaraminerals.com.au/ni43-101-pilgangoora-2025.pdf": ResourceReport(
        project_name="Pilgangoora Lithium-Tantalum Project",
        report_date="2025-09-30",
        indicated=ResourceEstimate(
            ore_tonnage_mt=213.0,
            grade=1.18,
            grade_unit="% Li₂O",
        ),
        inferred=ResourceEstimate(
            ore_tonnage_mt=96.4,
            grade=1.05,
            grade_unit="% Li₂O",
        ),
        source_url="https://www.pilbaraminerals.com.au/ni43-101-pilgangoora-2025.pdf",
    ),
    "https://www.newmont.com/ni43-101-boddington-2025.pdf": ResourceReport(
        project_name="Boddington Gold-Copper Mine",
        report_date="2025-12-31",
        indicated=ResourceEstimate(
            ore_tonnage_mt=587.0,
            grade=0.72,
            grade_unit="g/t Au",
            metal_content=13.6,
            metal_unit="Moz Au",
        ),
        inferred=ResourceEstimate(
            ore_tonnage_mt=185.0,
            grade=0.55,
            grade_unit="g/t Au",
            metal_content=3.3,
            metal_unit="Moz Au",
        ),
        source_url="https://www.newmont.com/ni43-101-boddington-2025.pdf",
    ),
    "https://www.barrick.com/ni43-101-pueblo-viejo-2025.pdf": ResourceReport(
        project_name="Pueblo Viejo Gold-Silver Mine",
        report_date="2025-12-31",
        indicated=ResourceEstimate(
            ore_tonnage_mt=175.0,
            grade=2.18,
            grade_unit="g/t Au",
            metal_content=12.4,
            metal_unit="Moz Au",
        ),
        inferred=ResourceEstimate(
            ore_tonnage_mt=42.0,
            grade=2.05,
            grade_unit="g/t Au",
            metal_content=2.8,
            metal_unit="Moz Au",
        ),
        source_url="https://www.barrick.com/ni43-101-pueblo-viejo-2025.pdf",
    ),
}


def locate_resource_tables(pdf_path: str) -> list[dict]:
    """扫描 PDF 页面，定位含储量数据的表格。

    Args:
        pdf_path: 本地 PDF 文件路径

    Returns:
        匹配到关键词的表格列表 (当前 mock 实现返回空)
    """
    # 实际实现中会使用 pdfplumber:
    # import pdfplumber
    # with pdfplumber.open(pdf_path) as pdf:
    #     for page in pdf.pages:
    #         tables = page.extract_tables()
    #         ...
    logger.info("[mineral-pdf-mcp] locate_resource_tables(%s) — mock mode, skipping real parse", pdf_path)
    return []


def validate_estimate(est: ResourceEstimate) -> Optional[str]:
    """校验资源量数据的合理性，返回警告信息或 None。

    校验规则:
    - 矿石量: 0.01 - 100000 Mt
    - 品位: 0.001 - 99 (% or g/t)
    - 金属量: 0.001 - 100000 (oz or t), 可为 None
    """
    if not (0.01 <= est.ore_tonnage_mt <= 100000):
        return f"ore_tonnage_mt out of range: {est.ore_tonnage_mt}"
    if not (0.001 <= est.grade <= 99):
        return f"grade out of range: {est.grade}"
    if est.metal_content is not None and not (0.001 <= est.metal_content <= 100000):
        return f"metal_content out of range: {est.metal_content}"
    return None
