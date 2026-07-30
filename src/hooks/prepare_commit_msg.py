#!/usr/bin/env python3
"""prepare-commit-msg 钩子: AI 自动生成提交信息。

用法:
    python prepare_commit_msg.py <commit_msg_file> [source]

作为 Git hook 时:
    Git 会传入 commit message 文件路径作为第一个参数,
    第二个参数是 source (message/commit/merge), 用于判断触发方式。
"""

import os
import sys

# 确保能导入项目模块
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.core.config import (
    get_version,
    is_prompt_active,
    get_file_types,
    is_global_enabled,
)
from src.core.git_utils import get_staged_files, get_staged_diff
from src.core.api_client import call_api, extract_content, clean_response
from src.core.prompts import load_system_prompt


def read_commit_message(file_path: str) -> str:
    """读取 commit message 文件。"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def write_commit_message(file_path: str, message: str) -> None:
    """写入 commit message 文件。"""
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(message)
    except OSError as e:
        print(f"[AI Commit Message] 错误: 无法写入文件: {e}")


def main() -> int:
    """主入口。"""
    version = get_version("1.0.0")

    # 检查是否启用
    if not is_prompt_active("message"):
        print("[AI Commit Message] 功能已禁用, 跳过提交信息生成。")
        return 0

    # 获取 commit message 文件路径和 source
    commit_msg_file = sys.argv[1] if len(sys.argv) > 1 else None
    source = sys.argv[2] if len(sys.argv) > 2 else None

    if not commit_msg_file or not os.path.exists(commit_msg_file):
        return 0

    # 如果是 -m 或 --amend, 不触发 AI
    if source in ("message", "commit"):
        return 0

    print(f"[AI Commit Message v{version}] 正在自动生成提交信息, 请稍候...")

    # 获取暂存区变更
    file_types = get_file_types()
    staged_files = get_staged_files(file_types)

    if not staged_files:
        return 0

    staged_diff = get_staged_diff(staged_files)
    if not staged_diff.strip():
        return 0

    # 加载 System Prompt
    system_prompt = load_system_prompt("message")

    # 构建用户消息
    user_content = (
        "请根据以下 git diff 生成一行简洁的提交信息 (commit message), "
        "只输出提交信息本身, 不要输出任何其他内容, 不要使用代码块标记:\n"
        f"```diff\n{staged_diff}\n```"
    )

    # 调用 API
    response = call_api(
        diff_content=staged_diff,
        user_prompt=user_content,
        system_prompt=system_prompt,
    )

    if response is None:
        print("[AI Commit Message] 警告: 调用 API 失败, 使用原始信息。")
        return 0

    ai_msg = clean_response(extract_content(response))

    if not ai_msg:
        print("[AI Commit Message] 警告: API 返回空响应, 使用原始信息。")
        return 0

    # 写入 AI 生成的提交信息到文件
    write_commit_message(commit_msg_file, ai_msg)
    print(f"[AI Commit Message] 已写入建议的提交信息:")
    print(f"  {ai_msg}")
    print(f"[AI Commit Message] 正在打开编辑器, 请编辑或确认后保存退出...")

    return 0


if __name__ == "__main__":
    sys.exit(main())
