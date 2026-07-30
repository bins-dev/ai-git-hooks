#!/usr/bin/env python3
"""交叉编译工具。

支持在不同平台编译 Linux/Windows 可执行文件:
    python cross_compile.py linux       # 编译 Linux 版本
    python cross_compile.py windows     # 编译 Windows 版本
    python cross_compile.py all         # 编译所有平台
    python cross_compile.py clean       # 清理构建产物

Linux 上编译 Windows (需要 wine 和交叉编译工具)。
Windows 上编译 Linux (需要 Docker)。
"""

import argparse
import glob
import os
import platform
import shutil
import subprocess
import sys
from typing import List, Optional


def get_project_root() -> str:
    """获取项目根目录。"""
    # cross_compile.py 在 src/tools/ 下
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def get_build_dir() -> str:
    """获取构建输出目录。"""
    return os.path.join(get_project_root(), "build")


def ensure_dirs(build_dir: str) -> None:
    """确保构建目录存在。"""
    os.makedirs(build_dir, exist_ok=True)


def get_target_platform() -> str:
    """返回当前目标平台。"""
    systems = {"Linux": "linux", "Windows": "windows", "Darwin": "macos"}
    return systems.get(platform.system(), platform.system().lower())


def generate_spec(
    target_name: str,
    script_path: str,
    build_dir: str,
    datas: Optional[List[tuple]] = None,
) -> str:
    """动态生成 PyInstaller spec 文件, 使用绝对路径确保跨平台兼容。"""
    spec_path = os.path.join(build_dir, f"{target_name}.spec")
    project_root = get_project_root()

    if datas is None:
        datas = []
        conf = os.path.join(project_root, "src", "config", "ai-tools.conf")
        if os.path.exists(conf):
            datas.append((conf, "."))
        review_md = os.path.join(project_root, "src", "prompts", "ai-review.md")
        if os.path.exists(review_md):
            datas.append((review_md, "."))
        commit_md = os.path.join(project_root, "src", "prompts", "ai-message.md")
        if os.path.exists(commit_md):
            datas.append((commit_md, "."))
        version_py = os.path.join(project_root, "src", "version.py")
        if os.path.exists(version_py):
            datas.append((version_py, "."))

        # installer 需要打包 ai-review 和 ai-message
        if target_name == "installer":
            linux_review = os.path.join(project_root, "build", "linux", "ai-review")
            linux_message = os.path.join(project_root, "build", "linux", "ai-message")
            win_review = os.path.join(project_root, "build", "windows", "ai-review.exe")
            win_message = os.path.join(project_root, "build", "windows", "ai-message.exe")
            macos_review = os.path.join(project_root, "build", "macos", "ai-review")
            macos_message = os.path.join(project_root, "build", "macos", "ai-message")
            
            current = get_target_platform()
            if current == "linux" and os.path.exists(linux_review) and os.path.exists(linux_message):
                datas.append((linux_review, "."))
                datas.append((linux_message, "."))
            elif current == "windows" and os.path.exists(win_review) and os.path.exists(win_message):
                datas.append((win_review, "."))
                datas.append((win_message, "."))
            elif current == "macos" and os.path.exists(macos_review) and os.path.exists(macos_message):
                datas.append((macos_review, "."))
                datas.append((macos_message, "."))

    hidden_imports_list = [
        "requests",
        "yaml",
        "urllib3",
        "charset_normalizer",
        "idna",
        "certifi",
    ]

    datas_str = ",\n        ".join(
        f'        ("{path}", "{dest}")'
        for path, dest in datas
    )

    hidden_str = ",\n        ".join(
        f'        "{mod}"'
        for mod in hidden_imports_list
    )

    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ["{script_path}"],
    pathex=[],
    binaries=[],
    datas=[
        {datas_str}
    ],
    hiddenimports=[
        {hidden_str}
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="{target_name}",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
'''

    with open(spec_path, "w", encoding="utf-8") as f:
        f.write(spec_content)

    return spec_path


def run_pyinstaller(
    target_name: str,
    script_path: str,
    spec_path: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> int:
    """运行 PyInstaller 编译指定目标。

    Args:
        target_name: 目标名称 (ai-review, ai-message, installer)
        script_path: Python 脚本路径
        spec_path: 可选的 spec 文件路径
        output_dir: 输出目录

    Returns:
        退出码
    """
    build_dir = get_build_dir()
    if output_dir is None:
        output_dir = os.path.join(build_dir, target_name)

    spec_file = generate_spec(target_name, script_path, build_dir)

    pyinstaller_cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--noconfirm",
        "--distpath", output_dir,
        spec_file,
    ]

    result = subprocess.run(pyinstaller_cmd, cwd=get_project_root())
    return result.returncode


def build_windows(build_dir: str) -> bool:
    """编译 Windows 版本。"""
    print("\n" + "=" * 50)
    print("  编译 Windows 版本")
    print("=" * 50)

    project_root = get_project_root()

    # 编译 ai-review
    print("\n[1/3] 编译 ai-review.exe...")
    rc = run_pyinstaller(
        "ai-review",
        os.path.join(project_root, "src", "hooks", "pre_commit.py"),
        output_dir=os.path.join(build_dir, "windows"),
    )
    print(f"ai-review.exe: {'OK' if rc == 0 else 'FAIL'}")

    # 编译 ai-message
    print("[2/3] 编译 ai-message.exe...")
    rc = run_pyinstaller(
        "ai-message",
        os.path.join(project_root, "src", "hooks", "prepare_commit_msg.py"),
        output_dir=os.path.join(build_dir, "windows"),
    )
    print(f"ai-message.exe: {'OK' if rc == 0 else 'FAIL'}")

    # 编译 installer
    print("[3/3] 编译 installer.exe...")
    install_src = os.path.join(project_root, "src", "tools", "deploy.py")
    rc = run_pyinstaller(
        "installer",
        install_src,
        output_dir=os.path.join(build_dir, "windows"),
    )
    print(f"installer.exe: {'OK' if rc == 0 else 'FAIL'}")

    return rc == 0


def build_linux(build_dir: str) -> bool:
    """编译 Linux 版本。"""
    print("\n" + "=" * 50)
    print("  编译 Linux 版本")
    print("=" * 50)

    project_root = get_project_root()

    # 编译 ai-review
    print("\n[1/3] 编译 ai-review...")
    rc = run_pyinstaller(
        "ai-review",
        os.path.join(project_root, "src", "hooks", "pre_commit.py"),
        output_dir=os.path.join(build_dir, "linux"),
    )
    print(f"ai-review: {'OK' if rc == 0 else 'FAIL'}")

    # 编译 ai-message
    print("[2/3] 编译 ai-message...")
    rc = run_pyinstaller(
        "ai-message",
        os.path.join(project_root, "src", "hooks", "prepare_commit_msg.py"),
        output_dir=os.path.join(build_dir, "linux"),
    )
    print(f"ai-message: {'OK' if rc == 0 else 'FAIL'}")

    # 编译 installer
    print("[3/3] 编译 installer...")
    install_src = os.path.join(project_root, "src", "tools", "deploy.py")
    rc = run_pyinstaller(
        "installer",
        install_src,
        output_dir=os.path.join(build_dir, "linux"),
    )
    print(f"installer: {'OK' if rc == 0 else 'FAIL'}")

    return rc == 0


def build_macos(build_dir: str) -> bool:
    """编译 macOS 版本。"""
    print("\n" + "=" * 50)
    print("  编译 macOS 版本")
    print("=" * 50)

    project_root = get_project_root()

    print("\n[1/3] 编译 ai-review...")
    rc = run_pyinstaller(
        "ai-review",
        os.path.join(project_root, "src", "hooks", "pre_commit.py"),
        output_dir=os.path.join(build_dir, "macos"),
    )
    print(f"ai-review: {'OK' if rc == 0 else 'FAIL'}")

    print("[2/3] 编译 ai-message...")
    rc = run_pyinstaller(
        "ai-message",
        os.path.join(project_root, "src", "hooks", "prepare_commit_msg.py"),
        output_dir=os.path.join(build_dir, "macos"),
    )
    print(f"ai-message: {'OK' if rc == 0 else 'FAIL'}")

    print("[3/3] 编译 installer...")
    install_src = os.path.join(project_root, "src", "tools", "deploy.py")
    rc = run_pyinstaller(
        "installer",
        install_src,
        output_dir=os.path.join(build_dir, "macos"),
    )
    print(f"installer: {'OK' if rc == 0 else 'FAIL'}")

    return rc == 0


def build_all() -> bool:
    """编译所有平台版本。"""
    project_root = get_project_root()
    build_dir = get_build_dir()
    ensure_dirs(build_dir)

    all_ok = True

    print("=" * 50)
    print("  AI Git Hooks - 全平台编译")
    print("=" * 50)

    current_system = get_target_platform()

    if current_system == "linux":
        all_ok = build_linux(build_dir) and all_ok
    elif current_system == "windows":
        all_ok = build_windows(build_dir) and all_ok
    elif current_system == "macos":
        all_ok = build_macos(build_dir) and all_ok
    else:
        print(f"警告: 未知平台 {current_system}")
        all_ok = build_linux(build_dir) and all_ok
        all_ok = build_windows(build_dir) and all_ok

    print("\n" + "=" * 50)
    if all_ok:
        print("  所有平台编译成功!")
    else:
        print("  部分平台编译失败!")
    print("=" * 50)

    return all_ok


def build_single(target: str) -> bool:
    """编译单个平台。"""
    build_dir = get_build_dir()
    ensure_dirs(build_dir)

    if target == "linux":
        return build_linux(build_dir)
    elif target == "windows":
        return build_windows(build_dir)
    elif target == "macos":
        return build_macos(build_dir)
    else:
        print(f"未知平台: {target}")
        print("支持: linux, windows, macos, all")
        return False


def clean_builds() -> None:
    """清理构建产物。"""
    build_dir = get_build_dir()

    if not os.path.exists(build_dir):
        print("构建目录不存在, 无需清理。")
        return

    # 只清理构建产物和目标目录，保留 venv、脚本、requirements 等
    keep_dirs = {"venv"}
    keep_patterns = {"build.sh", "build.bat", "build.py", "requirements.txt"}
    targets = ["linux", "windows", "macos"]

    for item in os.listdir(build_dir):
        if item in keep_dirs or item in keep_patterns:
            continue
        path = os.path.join(build_dir, item)
        # 清理目标目录
        if item in targets and os.path.isdir(path):
            shutil.rmtree(path)
            print(f"  [OK] 清理: {path}")
        # 清理 .spec 文件
        elif item.endswith(".spec"):
            os.remove(path)
            print(f"  [OK] 清理: {path}")

    print("清理完成。")


def show_output(build_dir: str) -> None:
    """显示已构建的文件。"""
    print("\n构建产物:")

    for target in ["linux", "windows", "macos"]:
        output_dir = os.path.join(build_dir, target)
        if os.path.exists(output_dir):
            print(f"\n[{target.upper()}]")
            for f in os.listdir(output_dir):
                path = os.path.join(output_dir, f)
                size = os.path.getsize(path)
                print(f"  {f} ({size / 1024 / 1024:.1f} MB)")


def main() -> int:
    """主入口。"""
    parser = argparse.ArgumentParser(
        description="AI Git Hooks 交叉编译工具",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "target",
        nargs="?",
        default="auto",
        choices=["auto", "linux", "windows", "macos", "all", "clean"],
        help="""目标平台:
  auto     - 根据当前平台自动选择 (默认)
  linux    - 编译 Linux 版本
  windows  - 编译 Windows 版本
  macos    - 编译 macOS 版本
  all      - 编译所有平台
  clean    - 清理构建产物""",
    )

    args = parser.parse_args()

    if args.target == "clean":
        clean_builds()
        return 0

    if args.target == "all":
        success = build_all()
        if success:
            show_output(get_build_dir())
        return 0 if success else 1

    if args.target == "auto":
        success = build_single(get_target_platform())
        if success:
            show_output(get_build_dir())
        return 0 if success else 1

    return 0 if build_single(args.target) else 1


if __name__ == "__main__":
    sys.exit(main())
