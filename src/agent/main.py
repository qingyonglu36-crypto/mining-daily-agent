"""矿权日报 Agent — CLI 入口.

用法:
    python -m src.agent.main "给我生成一份关于 Pilbara 锂矿的今日简报"
    python -m src.agent.main                         # 交互模式
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from src.agent.graph import build_graph

# 自动加载项目根目录的 .env 文件
_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)

# Windows GBK 终端编码修复
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

logger = logging.getLogger(__name__)

# 预置测试查询
_DEMO_QUERIES = [
    "给我生成一份关于 Pilbara 锂矿的今日简报",
    "生成一份关于刚果钴矿的近 7 天简报",
    "Chile copper mine daily report for the last 7 days",
]


def setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
        format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


async def run_agent(user_query: str) -> str:
    """运行 Agent，输入自然语言查询，返回 Markdown 日报。"""
    graph = build_graph()
    logger.info("[Agent] starting with query: %s", user_query)

    initial_state = {
        "user_query": user_query,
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

    result = await graph.ainvoke(initial_state)
    return result.get("final_output", "ERROR: No output generated")


async def main() -> None:
    setup_logging()

    # 从命令行参数获取查询
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        # 交互模式
        print("=" * 60)
        print("  矿权日报 Agent — Mining Daily Brief")
        print("=" * 60)
        print("\n预置查询:")
        for i, q in enumerate(_DEMO_QUERIES):
            print(f"  [{i+1}] {q}")
        print(f"  [q] 退出")
        print()

        choice = input("选择 (1/2/3/q): ").strip()
        if choice.lower() == "q":
            return
        try:
            idx = int(choice) - 1
            query = _DEMO_QUERIES[idx]
        except (ValueError, IndexError):
            query = input("请输入自定义查询: ").strip()
            if not query:
                print("查询不能为空")
                return

    print(f"\n> {query}\n")
    print("正在生成日报...\n")

    try:
        output = await run_agent(query)

        # 保存 Markdown 文件
        from datetime import date as _date
        safe_name = "".join(c for c in query[:30] if c.isalnum() or c.isspace()).strip().replace(" ", "_") or "daily_brief"
        filename = f"brief_{safe_name}_{_date.today().strftime('%Y%m%d')}.md"
        filepath = Path(__file__).resolve().parent.parent.parent / filename
        filepath.write_text(output, encoding="utf-8")

        print(output)
        print(f"\n{'='*60}")
        print(f"日报已保存: {filepath}")
    except Exception as e:
        logger.exception("[Agent] fatal error: %s", e)
        print(f"\n❌ 日报生成失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
