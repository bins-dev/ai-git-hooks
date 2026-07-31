#!/usr/bin/env python3
"""AI Git Hooks 命令行入口。

用法:
    python cli.py <command> [options]

Commands:
    install     在当前 Git 仓库安装 hooks
    uninstall   移除已安装的 hooks
    build       编译 Linux/Windows 可执行文件
    --help      显示帮助
"""

import argparse
import sys
import os

# 确保能导入项目模块 (需要项目根目录在 sys.path 中, 以便 `from src.xxx import ...` 生效)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def run_install(args: argparse.Namespace) -> int:
    """运行安装/部署。"""
    from src.tools.deploy import deploy, find_git_root

    git_root = args.git_root or find_git_root()
    try:
        deploy(git_root)
    except Exception as e:
        print(f"安装失败: {e}")
        return 1
    return 0


def run_uninstall(args: argparse.Namespace) -> int:
    """运行卸载。"""
    from src.tools.deploy import cleanup, find_git_root

    git_root = args.git_root or find_git_root()
    try:
        cleanup(git_root)
    except Exception as e:
        print(f"卸载失败: {e}")
        return 1
    return 0


def run_build(args: argparse.Namespace) -> int:
    """运行编译。"""
    from src.tools.cross_compile import build_all, build_single

    target = args.platform or "auto"
    if target == "all" or target == "auto":
        return 0 if build_all() else 1
    else:
        return 0 if build_single(target) else 1


def show_help() -> None:
    """显示帮助信息。"""
    help_text = """AI Git Hooks - 命令行工具

用法:
    python cli.py <command> [options]

Commands:
    install      在当前 Git 仓库安装 hooks
    uninstall    移除已安装的 hooks
    build        编译 Linux/Windows 可执行文件

Options:
    --git-root PATH   指定 Git 仓库根目录
    --platform TARGET 编译目标平台 (linux/windows/all)

Examples:
    python cli.py install
    python cli.py install --git-root /path/to/repo
    python cli.py uninstall
    python cli.py build --platform linux
    python cli.py build --platform all
"""
    print(help_text)


def main() -> int:
    """主入口。"""
    parser = argparse.ArgumentParser(
        prog="ai-git-hooks",
        description="AI Git Hooks - 命令行工具",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument("command", nargs="?", default="help", help="命令")
    parser.add_argument("--git-root", help="Git 仓库根目录")
    parser.add_argument("--platform", help="编译目标平台 (linux/windows/all)")

    args = parser.parse_args()

    if args.command in ("install", "deploy"):
        return run_install(args)
    elif args.command in ("uninstall", "remove", "cleanup"):
        return run_uninstall(args)
    elif args.command in ("build", "compile"):
        return run_build(args)
    elif args.command in ("help", "--help", "-h"):
        show_help()
        return 0
    else:
        print(f"未知命令: {args.command}")
        show_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
