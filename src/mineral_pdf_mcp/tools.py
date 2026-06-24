"""mineral-pdf-mcp — Tool 实现: extract_resources."""

import logging
from urllib.parse import urlparse

from src.shared.models import MCPToolResponse
from src.mineral_pdf_mcp.parser import _MOCK_REPORTS, validate_estimate

logger = logging.getLogger(__name__)


async def extract_resources(pdf_url: str) -> MCPToolResponse:
    """从 NI 43-101 PDF 报告抽取 Indicated/Inferred 储量。

    Args:
        pdf_url: NI 43-101 报告的 PDF URL或本地路径
    """
    logger.info("[mineral-pdf-mcp] extract_resources(url=%s)", pdf_url)

    if not pdf_url:
        return MCPToolResponse.fail("pdf_url is required")

    try:
        # Mock 模式: 直接查找预置报告
        report = _MOCK_REPORTS.get(pdf_url)
        if report is None:
            # 尝试模糊匹配
            for key, val in _MOCK_REPORTS.items():
                if pdf_url in key or key in pdf_url:
                    report = val
                    break

        if report is None:
            return MCPToolResponse.fail(
                f"No NI 43-101 report found for URL: {pdf_url}. "
                f"Available reports: {list(_MOCK_REPORTS.keys())}"
            )

        # 数据校验
        warnings = []
        for label, est in [("indicated", report.indicated), ("inferred", report.inferred)]:
            if w := validate_estimate(est):
                warnings.append(f"{label}: {w}")

        result = report.model_dump(mode="json")
        if warnings:
            result["warnings"] = warnings

        return MCPToolResponse.ok(result)

    except Exception as e:
        logger.error("[mineral-pdf-mcp] extract_resources failed: %s", e)
        return MCPToolResponse.fail(str(e))
