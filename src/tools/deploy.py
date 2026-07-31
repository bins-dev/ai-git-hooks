#!/usr/bin/env python3
"""Git Hooks 安装/部署工具。

用法:
    python deploy.py                    # 当前仓库一键安装
    python deploy.py --cleanup          # 移除已安装的 hooks
    python deploy.py --dry-run          # 显示将部署哪些文件
"""

import os
import sys
import stat
import shutil
import argparse

# 确保能导入项目模块
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)


def get_project_root() -> str:
    """获取项目根目录。"""
    return PROJECT_ROOT


def find_git_root() -> str:
    """找到 Git 仓库根目录。"""
    import subprocess
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
        pass

    # 回退到当前目录
    return os.getcwd()


def _is_frozen() -> bool:
    """判断是否被 PyInstaller 编译为可执行文件。"""
    return getattr(sys, "frozen", False)


def _get_resource_dir() -> str:
    """获取资源文件所在目录。编译后使用 _MEIPASS，开发环境使用源码目录。"""
    if _is_frozen():
        return sys._MEIPASS
    return os.path.join(PROJECT_ROOT, "src", "config")


def _get_prompts_dir() -> str:
    """获取提示词文件所在目录。编译后使用 _MEIPASS，开发环境使用源码目录。"""
    if _is_frozen():
        return sys._MEIPASS
    return os.path.join(PROJECT_ROOT, "src", "prompts")


def get_file_name() -> str:
    """根据平台返回可执行文件名。"""
    if sys.platform == "win32":
        return "ai-hooks.exe"
    return "ai-hooks"


def get_deploy_version() -> str:
    """从 version.py 读取版本号。"""
    try:
        from src.core.config import get_version
        return get_version()
    except ImportError:
        return "?.?.?"


def _make_executable(path: str) -> None:
    """设置文件可执行权限 (跨平台)。

    Windows 上 chmod 不影响实际可执行性 (由文件扩展名决定),
    但调用不会报错; Unix 上设置 0o755。
    """
    try:
        os.chmod(path, 0o755)
    except OSError:
        pass


def _to_posix_path(path: str) -> str:
    """将路径转换为 POSIX 风格 (/ 分隔符)。

    用于写入 sh 脚本中的路径, 确保 Git for Windows 自带的 bash
    能正确解析 (反斜杠在 sh 双引号中可能引起歧义)。
    在 Windows 上, 形如 C:/Users/... 的路径可以被 bash 和 .exe 同时接受。
    """
    return path.replace("\\", "/")


def deploy(git_root: str) -> None:
    """部署 Git Hooks。"""
    hooks_dir = os.path.join(git_root, ".git", "hooks")
    ai_tools_dir = os.path.join(hooks_dir, "ai-tools")

    config_dir = _get_resource_dir()
    prompts_dir = _get_prompts_dir()

    # 源文件
    files_to_copy = [
        (os.path.join(config_dir, "ai-tools.conf"), "config", "ai-tools.conf"),
        (os.path.join(prompts_dir, "ai-review.md"), "prompts", "ai-review.md"),
        (os.path.join(prompts_dir, "ai-message.md"), "prompts", "ai-message.md"),
    ]

    # 创建部署目录
    os.makedirs(ai_tools_dir, exist_ok=True)

    print(f"Git 仓库: {git_root}")
    print(f"部署目录: {ai_tools_dir}")
    print()

    # 复制静态文件
    for src_path, subdir, dst_name in files_to_copy:
        if os.path.exists(src_path):
            shutil.copy2(src_path, os.path.join(ai_tools_dir, dst_name))
            print(f"  [OK] {dst_name}")
        else:
            print(f"  [!] 跳过 {dst_name} (文件不存在)")

    review_exe = "ai-review.exe" if sys.platform == "win32" else "ai-review"
    message_exe = "ai-message.exe" if sys.platform == "win32" else "ai-message"

    # 部署 ai-review 和 ai-message
    for exe_name in [review_exe, message_exe]:
        if os.path.exists(os.path.join(config_dir, exe_name)):
            shutil.copy2(
                os.path.join(config_dir, exe_name),
                os.path.join(ai_tools_dir, exe_name)
            )
            print(f"  [OK] {exe_name}")
        elif _is_frozen():
            src = os.path.join(sys._MEIPASS, exe_name)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(ai_tools_dir, exe_name))
                print(f"  [OK] {exe_name}")

    # pre-commit (代码审查)
    # 注意: Git for Windows 通过自带的 sh 解释执行 hook, 查找不带扩展名的文件,
    # .bat 后缀的 hook 不会被调用, 因此在所有平台都创建 sh 脚本。
    # 路径使用 POSIX 风格 (/) 以确保 sh 能正确解析。
    pre_commit_path = os.path.join(hooks_dir, "pre-commit")
    review_path = _to_posix_path(os.path.join(ai_tools_dir, review_exe))
    pre_commit_content = f'#!/bin/sh\nexec "{review_path}" --review\n'

    with open(pre_commit_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(pre_commit_content)
    _make_executable(pre_commit_path)
    print(f"  [OK] pre-commit -> {review_exe}")

    # prepare-commit-msg (提交信息生成)
    hook_path = os.path.join(hooks_dir, "prepare-commit-msg")
    message_path = _to_posix_path(os.path.join(ai_tools_dir, message_exe))
    hook_content = f'#!/bin/sh\nexec "{message_path}" "$@"\n'

    with open(hook_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(hook_content)
    _make_executable(hook_path)
    print(f"  [OK] prepare-commit-msg -> {message_exe}")

    version = get_deploy_version()

    print()
    print("=" * 40)
    print("安装完成!")
    print(f"版本: {version}")
    print(f"配置文件: {os.path.join(ai_tools_dir, 'ai-tools.conf')}")
    print("=" * 40)


def cleanup(git_root: str) -> None:
    """清理已安装的 hooks。"""
    hooks_dir = os.path.join(git_root, ".git", "hooks")
    ai_tools_dir = os.path.join(hooks_dir, "ai-tools")

    print(f"清理 Git 仓库: {git_root}")
    print()

    files_to_remove = [
        os.path.join(hooks_dir, "pre-commit"),
        os.path.join(hooks_dir, "pre-commit.bat"),
        os.path.join(hooks_dir, "prepare-commit-msg"),
        os.path.join(hooks_dir, "prepare-commit-msg.bat"),
        ai_tools_dir,
    ]

    for path in files_to_remove:
        if os.path.exists(path):
            try:
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                print(f"  [OK] 已删除: {path}")
            except OSError as e:
                print(f"  [!] 删除失败 {path}: {e}")

    print()
    print("清理完成。")


def main() -> None:
    """主入口。"""
    parser = argparse.ArgumentParser(description="AI Git Hooks 安装/部署工具")
    parser.add_argument("git_root", nargs="?", default=None, help="Git 仓库根目录")
    parser.add_argument("--cleanup", action="store_true", help="清理已安装的 hooks")
    parser.add_argument("--dry-run", action="store_true", help="显示部署信息但不执行")

    args = parser.parse_args()

    if args.cleanup:
        try:
            git_root = args.git_root or find_git_root()
        except Exception:
            print("错误: 请提供 Git 仓库根目录 (--cleanup /path/to/repo)")
            sys.exit(1)
        cleanup(git_root)
        return

    git_root = args.git_root
    if not git_root:
        try:
            git_root = find_git_root()
        except Exception:
            print("错误: 未在当前位置找到 Git 仓库。")
            print("请手动指定仓库路径: python deploy.py /path/to/repo")
            sys.exit(1)

    if args.dry_run:
        print(f"Git 仓库: {git_root}")
        print(f"将部署到: {os.path.join(git_root, '.git', 'hooks')}")
        print()
        print("将部署的文件:")
        print("  - hooks/pre-commit")
        print("  - hooks/prepare-commit-msg")
        print("  - hooks/ai-tools/ai-tools.conf")
        print("  - hooks/ai-tools/ai-review.md")
        print("  - hooks/ai-tools/ai-message.md")
        return

    try:
        deploy(git_root)
    except Exception as e:
        print(f"安装失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
