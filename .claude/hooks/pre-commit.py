#!/usr/bin/env python3
"""
pre-commit hook — Claude Code 自动化护栏
在每次提交前自动运行：代码规范检查 → 类型检查 → 基础测试
"""

import subprocess
import sys
import os
from pathlib import Path


def run_check(name: str, cmd: list[str]) -> bool:
    """运行单个检查，返回是否通过"""
    print(f"\n{'='*60}")
    print(f"  [{name}] 运行中...")
    print(f"{'='*60}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"  ✅ {name} — 通过")
        return True
    else:
        print(f"  ❌ {name} — 失败")
        print(f"  {result.stderr[-500:]}")
        return False


def get_changed_files(project_root: Path) -> list[str]:
    """获取本次变更的 Python 文件（兼容 git / 非 git 项目）"""
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
            capture_output=True, text=True, cwd=project_root,
        )
        if result.returncode == 0 and result.stdout.strip():
            files = [f for f in result.stdout.strip().split("\n") if f.endswith(".py")]
            if files:
                return files
    except FileNotFoundError:
        pass

    print("  (非 git 项目或无 staged 变更，回退到 src/ 全量扫描)")
    py_files = sorted(Path("src").glob("**/*.py"))
    return [str(f) for f in py_files]


def main():
    project_root = Path(__file__).resolve().parent.parent.parent
    os.chdir(project_root)

    changed_files = get_changed_files(project_root)
    if not changed_files:
        print("OK: 无 Python 文件变更，跳过检查")
        return 0

    print(f"  {len(changed_files)} 个 Python 文件待检查:")
    for f in changed_files:
        print(f"   - {f}")

    all_passed = True

    # 1. Ruff lint 检查
    if changed_files:
        all_passed &= run_check(
            "Ruff Lint",
            ["ruff", "check", "--select=E,F,W", *changed_files]
        )

    # 2. 类型检查 (mypy) — 配置在 pyproject.toml
    if changed_files and (project_root / "pyproject.toml").exists():
        all_passed &= run_check(
            "Mypy 类型检查",
            ["mypy", *changed_files]
        )

    # 3. 单元测试 (仅运行变更模块的测试)
    test_paths = []
    for f in changed_files:
        module = Path(f).parent.name
        test_file = Path(f"tests/test_{module}.py")
        if test_file.exists():
            test_paths.append(str(test_file))

    if test_paths:
        all_passed &= run_check(
            "单元测试",
            ["pytest", "-x", "-q", *test_paths]
        )
    else:
        print("  (跳过: 未找到对应测试文件)")

    if all_passed:
        print("\n  所有检查通过！")
        return 0
    else:
        print("\n  检查未通过！请修复后重试。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
