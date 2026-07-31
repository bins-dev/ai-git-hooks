#!/usr/bin/env python3
"""Prompt 文件管理。"""

import os
from typing import Optional


def get_script_dir() -> str:
    """获取当前脚本所在目录。"""
    return os.path.dirname(os.path.abspath(__file__))


def get_project_root() -> str:
    """获取项目根目录。"""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def get_ai_tools_dir() -> Optional[str]:
    """获取 AI 工具目录 (通常是 .git/hooks/ai-tools/)。"""
    # 尝试从 Git 仓库获取
    import subprocess
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
        if result.returncode == 0:
            hooks_dir = os.path.join(result.stdout.strip(), ".git", "hooks", "ai-tools")
            if os.path.isdir(hooks_dir):
                return hooks_dir
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


def load_system_prompt(prompt_type: str = "review") -> str:
    """加载 System Prompt。

    Args:
        prompt_type: "review" (代码审查) 或 "message" (提交信息)

    Returns:
        System Prompt 文本

    搜索优先级:
    1. .git/hooks/ai-tools/{prompt_type} 目录下的 ai-{prompt_type}.md
    2. .git/hooks/ 目录下的 ai-{prompt_type}.md
    4. 项目 src/prompts/ 目录
    5. 默认值
    """
    prompt_file = f"ai-{prompt_type}.md"
    search_paths = [
        # Git hooks 目录优先级最高
        get_ai_tools_dir(),
        None,  # 下面单独处理
    ]

    git_root = None
    try:
        import subprocess
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
        if result.returncode == 0:
            git_root = result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    if git_root:
        hooks_dir = os.path.join(git_root, ".git", "hooks")
        ai_tools_dir = os.path.join(hooks_dir, "ai-tools")
        search_paths = [ai_tools_dir, hooks_dir] + search_paths[1:]

    # 项目源码目录
    project_root = get_project_root()
    src_prompts = os.path.join(project_root, "src", "prompts")

    all_paths = search_paths + [src_prompts]

    for dir_path in all_paths:
        if not dir_path:
            continue
        full_path = os.path.join(dir_path, prompt_file)
        if os.path.isfile(full_path):
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                continue

    # 默认回退
    defaults = {
        "review": "你是一名资深软件工程师, 正在进行代码审查。",
        "message": "你是一名资深软件工程师, 擅长编写 Git 提交信息。",
    }
    return defaults.get(prompt_type, "")


def get_prompt_file_path(prompt_type: str = "review") -> Optional[str]:
    """获取 Prompt 文件路径 (用于显示)。"""
    prompt_file = f"ai-{prompt_type}.md"
    git_root = None
    try:
        import subprocess
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
        if result.returncode == 0:
            git_root = result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    if git_root:
        ai_tools_dir = os.path.join(git_root, ".git", "hooks", "ai-tools")
        full_path = os.path.join(ai_tools_dir, prompt_file)
        if os.path.isfile(full_path):
            return full_path

    project_root = get_project_root()
    for dir_path in ["src/prompts"]:
        full_path = os.path.join(project_root, dir_path, prompt_file)
        if os.path.isfile(full_path):
            return full_path

    return None
