#!/usr/bin/env python3
"""pre-commit 钩子: AI 代码审查。

用法:
    python pre_commit.py

作为 Git hook 时:
    直接通过 stdin 接收 commit 信息（如果有 pre-commit-message）。
    默认不接收任何输入。
"""

import sys
import os

# 确保能导入项目模块
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.core.config import get_version, is_prompt_active, get_file_types
from src.core.git_utils import get_staged_files, get_staged_diff
from src.core.api_client import call_api, extract_content
from src.core.prompts import load_system_prompt
from src.core.api_client import ask_continue


def is_message_from_editor(original_msg: str) -> bool:
    """判断消息是否来自编辑器模板。"""
    if not original_msg:
        return True
    lines = original_msg.split("\n")[:5]
    for line in lines:
        if "Please enter the commit message" in line:
            return True
        if line.strip().startswith("#"):
            return True
    return False


def main() -> int:
    """主入口。"""
    version = get_version("1.0.0")

    # 检查是否启用
    if not is_prompt_active("review"):
        print("[AI Code Review] 功能已禁用, 跳过审查。")
        return 0

    print(f"[AI Code Review v{version}] 正在准备代码进行 AI 分析...")

    # 获取暂存区变更
    file_types = get_file_types()
    staged_files = get_staged_files(file_types)

    if not staged_files:
        print(f"[AI Code Review] 没有发现指定文件类型的暂存变更。跳过分析。")
        return 0

    staged_diff = get_staged_diff(staged_files)

    if not staged_diff.strip():
        print(f"[AI Code Review] 没有代码差异。跳过分析。")
        return 0

    print(f"[AI Code Review] 正在调用 LLM 进行代码审查, 请稍候...")

    # 加载 System Prompt
    system_prompt = load_system_prompt("review")
    if not system_prompt:
        print("[AI Code Review] 错误: 无法加载 ai-review.md")
        return 1

    # 构建用户消息
    user_content = f"请审查以下代码变更:\n```diff\n{staged_diff}\n```"

    # 调用 API
    response = call_api(
        diff_content=staged_diff,
        user_prompt=user_content,
        system_prompt=system_prompt,
    )

    if response is None:
        print("[AI Code Review] 警告: 调用 API 失败。")
        if not ask_continue("是否要继续提交代码？(y/N): "):
            return 1
        return 0

    content = extract_content(response)
    if not content or not content.strip():
        print("[AI Code Review] 警告: API 返回空响应。")
        if not ask_continue("是否要继续提交代码？(y/N): "):
            return 1
        return 0

    # 显示审查结果
    print()
    print("-" * 55)
    print(content.strip())
    print("-" * 55)
    print()

    # 交互确认
    if not ask_continue("AI 已完成代码审查, 是否继续提交？(y/N): "):
        print("[AI Code Review] 提交已中止。")
        return 1

    print("[AI Code Review] 用户选择继续提交...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
