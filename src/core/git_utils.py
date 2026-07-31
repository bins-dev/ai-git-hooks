#!/usr/bin/env python3
"""Git 工具函数。"""

import os
import re
import subprocess
from typing import List, Optional


def get_staged_files(file_types: Optional[List[str]] = None) -> List[str]:
    """获取暂存区中匹配文件类型的文件列表。

    Args:
        file_types: 文件类型过滤器, 如 ["*.py", "*.js"]

    Returns:
        匹配的文件路径列表
    """
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30,
        )
        if result.returncode != 0:
            return []
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []

    all_files = [f for f in result.stdout.strip().split("\n") if f]
    if not file_types:
        return all_files

    # 构建正则表达式: 匹配文件后缀
    patterns = []
    for ft in file_types:
        ext = ft.replace("*", "").replace(".", r"\.")
        patterns.append(re.escape(os.path.sep) + ext + r"$")
        patterns.append(ext + r"$")

    if not patterns:
        return all_files

    combined_pattern = "|".join(patterns)
    matched = [f for f in all_files if re.search(combined_pattern, f)]
    return matched


def get_staged_diff(file_paths: Optional[List[str]] = None) -> str:
    """获取暂存区的代码差异。

    Args:
        file_paths: 指定文件路径, 如果为 None 则获取全部暂存差异

    Returns:
        git diff 输出
    """
    try:
        cmd = ["git", "diff", "--cached", "--"] + (file_paths or [])
        result = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30,
        )
        if result.returncode != 0:
            return ""
        return result.stdout or ""
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def get_git_root() -> Optional[str]:
    """获取 Git 仓库根目录。"""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


def get_git_hooks_dir() -> Optional[str]:
    """获取 .git/hooks 目录路径。"""
    git_root = get_git_root()
    if not git_root:
        return None
    return os.path.join(git_root, ".git", "hooks")


def get_is_git_repository() -> bool:
    """检查当前目录是否在 Git 仓库中。"""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
        return result.stdout.strip().lower() == "true"
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
