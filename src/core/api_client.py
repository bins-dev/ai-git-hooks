#!/usr/bin/env python3
"""LLM API 客户端。"""

import json
import re
from typing import Any, Dict, Optional

import requests
from requests.exceptions import RequestException

from src.core.config import get_model_config
from src.core.prompts import load_system_prompt


def create_payload(
    system_prompt: Optional[str] = None,
    user_content: str = "",
    temperature: float = 0.1,
) -> Dict[str, Any]:
    """创建 API 请求负载。

    Args:
        system_prompt: System 提示词
        user_content: User 消息内容
        temperature: 采样温度

    Returns:
        API 请求负载字典
    """
    if system_prompt is None:
        system_prompt = "你是一名资深软件工程师。"

    model_config = get_model_config()
    return {
        "model": model_config.get("model_name", ""),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "stream": False,
        "temperature": temperature,
        "chat_template_kwargs": {"enable_thinking": False},
    }


def call_api(
    diff_content: str,
    user_prompt: str = "",
    system_prompt: Optional[str] = None,
    temperature: float = 0.1,
    timeout: int = 120,
) -> Optional[Dict[str, Any]]:
    """调用 LLM API。

    Args:
        diff_content: git diff 内容
        user_prompt: 用户提示词
        system_prompt: System 提示词
        temperature: 采样温度
        timeout: 超时秒数

    Returns:
        {"content": "...", "status_code": 200} 或 None (失败)
    """
    model_config = get_model_config()
    api_base_url = model_config.get("api_base_url", "")
    api_token = model_config.get("api_token", "")

    if not api_base_url:
        print("[API] 错误: 未配置 api_base_url")
        return None

    if not diff_content.strip():
        print("[API] 警告: 没有差异内容可发送")
        return {"content": "", "status_code": 200}

    if system_prompt is None:
        system_prompt = load_system_prompt()

    if not user_prompt:
        user_prompt = f"请审查以下代码变更:\n```diff\n{diff_content}\n```"

    payload = create_payload(system_prompt, user_prompt, temperature)

    url = f"{api_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}" if api_token else "",
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        if resp.status_code != 200:
            print(f"[API] 警告: HTTP {resp.status_code}")
            print(f"[API] 响应: {resp.text[:500]}")
            return None

        return {"content": resp.json()["choices"][0]["message"]["content"], "status_code": 200}

    except (RequestException, KeyError, IndexError, json.JSONDecodeError) as e:
        print(f"[API] 错误: {e}")
        return None


def extract_content(response: Optional[Dict[str, Any]]) -> str:
    """从 API 响应中提取内容。"""
    if response is None:
        return ""
    if not isinstance(response, dict):
        return str(response)
    return response.get("content", "")


def clean_response(content: str) -> str:
    """清理 AI 响应中的 Markdown 代码块标记。"""
    if not content:
        return ""
    # 去除 ```diff ... ``` 和 ``` ... ``` 包裹
    content = re.sub(r"^[\s\n]*```(?:diff)?\s*[\n]?", "", content)
    content = re.sub(r"[\s\n]*```\s*$", "", content)
    content = content.strip()

    # 检查是否被截断 (末尾有未闭合符号)
    if re.search(r'["({\[\s<]$', content[-50:] if len(content) > 50 else content):
        print("[API] 警告: AI 响应可能被截断")
    return content


def ask_continue(prompt: str = "你是否要继续？(y/N)") -> bool:
    """交互式询问用户是否继续。

    Git hook 执行时 stdin 通常被 git 重定向 (非 tty), 直接读 sys.stdin 会
    立即 EOF。需要打开控制台设备读取用户输入:
      - Unix: /dev/tty
      - Windows: CONIN$ (控制台输入设备, 等价于 /dev/tty)

    Returns:
        True=继续, False=中止
    """
    import sys

    print(prompt, flush=True)

    # Windows: 优先从 CONIN$ 读取控制台输入
    if sys.platform == "win32":
        try:
            with open("CONIN$", "r", encoding="utf-8", errors="replace") as con:
                answer = con.readline().strip().lower()
            return answer in ("y", "yes")
        except (OSError, ValueError):
            # CONIN$ 不可用 (例如非控制台环境), 回退到 stdin
            pass
        if sys.stdin.isatty():
            try:
                answer = input().strip().lower()
                return answer in ("y", "yes")
            except (EOFError, OSError):
                return False
        return False

    # Unix 类系统优先使用 /dev/tty (避免 git hook 占用 stdin)
    try:
        with open("/dev/tty", "r") as tty:
            answer = tty.readline().strip().lower()
        return answer in ("y", "yes")
    except (OSError, IOError):
        # TTY 不可用时, 回退到 stdin
        if sys.stdin.isatty():
            try:
                answer = input().strip().lower()
                return answer in ("y", "yes")
            except EOFError:
                return False
        return False
