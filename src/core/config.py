#!/usr/bin/env python3
"""统一配置文件读取和解析。"""

import os
import sys
import yaml
from typing import Any, Dict, Optional


class Config:
    """配置文件管理类。"""

    _instance: Optional["Config"] = None
    _config: Dict[str, Any] = {}

    def __init__(self, config_path: Optional[str] = None):
        if self._instance is not None:
            raise RuntimeError("Use Config.load() instead of Config()")
        self._config_path = config_path

    @classmethod
    def load(cls, config_path: Optional[str] = None) -> "Config":
        if cls._instance is None:
            cls._instance = cls(config_path)
            cls._instance._read()
        return cls._instance

    @staticmethod
    def _get_script_directory() -> str:
        """获取脚本所在目录。编译后使用 sys.argv[0] 获取实际位置。"""
        if getattr(sys, "frozen", False):
            return os.path.dirname(os.path.abspath(sys.argv[0]))
        return os.path.dirname(os.path.abspath(__file__))

    @staticmethod
    def _find_config_paths(script_dir: str) -> list:
        """按优先级列出可能的配置文件路径。"""
        hooks_ai_dir = script_dir
        hooks_dir = os.path.normpath(os.path.join(os.path.dirname(script_dir), "..", "hooks"))

        # 2. 项目结构 (开发模式)
        base = os.path.basename(script_dir.rstrip(os.sep))
        if base in ("hooks", "tools"):
            _src = os.path.dirname(script_dir)
        else:
            _src = script_dir
        project_root = os.path.dirname(os.path.normpath(_src))

        # 3. git rev-parse 获取仓库根目录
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

        # 按优先级排列
        ordered = [
            hooks_ai_dir,       # .git/hooks/ai-tools/
            hooks_dir,          # .git/hooks/
            project_root,       # 项目根目录
            os.path.dirname(script_dir),            # src/ 目录
            os.getcwd(),        # 当前工作目录
        ]

        if git_root:
            ordered.insert(2, git_root)

        resolved = []
        for d in ordered:
            if not d:
                continue
            for base in [d, os.path.dirname(d), os.path.join(d, "config")]:
                if not base:
                    continue
                if base not in resolved:
                    resolved.append(base)

        return resolved

    @classmethod
    def _read(cls):
        """读取配置文件。"""
        # 如果已指定路径且文件存在，直接读取
        if cls._instance._config_path and os.path.exists(cls._instance._config_path):
            with open(cls._instance._config_path, "r", encoding="utf-8") as f:
                cls._config.clear()
                cls._config.update(yaml.safe_load(f) or {})
            return

        script_dir = cls._get_script_directory()
        search_dirs = cls._find_config_paths(script_dir)

        for directory in search_dirs:
            possible_files = [
                "ai-tools.conf",
                os.path.join("ai", "ai-tools.conf"),
            ]
            for filename in possible_files:
                path = os.path.join(directory, filename)
                if path and os.path.exists(path):
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            cls._config.clear()
                            cls._config.update(yaml.safe_load(f) or {})
                        cls._instance._config_path = path
                        return
                    except OSError:
                        continue

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        return cls._config.get(key, default) if cls._instance else default

    @classmethod
    def get_all(cls) -> Dict[str, Any]:
        return cls._config.copy() if cls._instance else {}

    @classmethod
    def reset(cls):
        """重置单例, 用于测试。"""
        cls._instance = None
        cls._config = {}


def get_version(default: str = "?.?.?") -> str:
    """从 version.py 读取版本号。"""
    # 优先从 import 读取 (开发环境)
    try:
        from src.version import __version__
        return __version__
    except ImportError:
        pass
    # 编译后 frozen 模式，从 _MEIPASS 直接读取文件
    if getattr(sys, "frozen", False):
        try:
            version_path = os.path.join(sys._MEIPASS, "version.py")
            with open(version_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("__version__"):
                        return line.split("=")[1].strip().strip('"\'')
        except FileNotFoundError:
            pass
    return default


def get_model_config() -> Dict[str, str]:
    Config.load()
    return {
        "model_name": Config.get("model_name", ""),
        "api_base_url": Config.get("api_base_url", ""),
        "api_token": Config.get("api_token", ""),
    }


def get_file_types() -> list:
    Config.load()
    default_types = [
        "*.py", "*.js", "*.ts", "*.jsx", "*.tsx",
        "*.vue", "*.go", "*.java", "*.cpp", "*.c",
        "*.h", "*.rs", "*.cs", "*.sh",
    ]
    return Config.get("file_types", default_types)


def is_prompt_active(prompt_type: str) -> bool:
    """判断某个 prompt 是否激活。

    优先级: prompt_type_enable > enable
    """
    Config.load()

    global_enable = Config.get("enable", True)
    if not _parse_bool(global_enable):
        return False

    # 根据 prompt_type 获取对应的 enable 配置
    enable_key = f"{prompt_type}_enable"
    prompt_enable = Config.get(enable_key, True)
    return _parse_bool(prompt_enable)


def is_global_enabled() -> bool:
    Config.load()
    enable = Config.get("enable", True)
    return _parse_bool(enable)


def _parse_bool(value) -> bool:
    """安全地将各种类型的值解析为布尔值。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() not in ("false", "no", "0", "off", "false")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value != 0
    return True
