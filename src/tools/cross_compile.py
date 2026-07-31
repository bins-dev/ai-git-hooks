#!/usr/bin/env python3
"""构建工具。

用法:
    python cross_compile.py             # 根据当前系统编译
    python cross_compile.py build       # 根据当前系统编译
    python cross_compile.py windows     # 编译 Windows 版本
    python cross_compile.py linux       # 编译 Linux 版本
    python cross_compile.py macos       # 编译 macOS 版本
    python cross_compile.py all         # 编译当前系统可用的全部目标
    python cross_compile.py clean       # 清理构建产物
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from typing import List, Optional


def get_project_root() -> str:
    """获取项目根目录。"""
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
    output_dir: Optional[str] = None,
) -> str:
    """动态生成 PyInstaller spec 文件。"""
    spec_path = os.path.join(build_dir, f"{target_name}.spec")
    project_root = get_project_root()

    is_installer = target_name == "installer"
    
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
        
        # installer 需要打包 ai-review 和 ai-message 可执行文件
        if is_installer:
            if output_dir and isinstance(output_dir, str):
                review_exe = os.path.join(output_dir, "ai-review" if sys.platform != "win32" else "ai-review.exe")
                message_exe = os.path.join(output_dir, "ai-message" if sys.platform != "win32" else "ai-message.exe")
            else:
                raise ValueError("output_dir is required when building installer")
            
            if os.path.exists(review_exe) and os.path.exists(message_exe):
                datas.append((review_exe, "."))
                datas.append((message_exe, "."))
            elif os.path.exists(review_exe) or os.path.exists(message_exe):
                missing = "ai-review" if not os.path.exists(review_exe) else "ai-message"
                raise ValueError(f"installer requires both ai-review and ai-message; {missing} not found at {os.path.dirname(review_exe)}/{missing}")
            else:
                raise ValueError(f"installer requires both ai-review and ai-message; neither found in {os.path.dirname(review_exe)}/")

    hidden_imports_list = [
        "requests",
        "yaml",
        "urllib3",
        "charset_normalizer",
        "idna",
        "certifi",
    ]

    # 使用 repr() 写入路径, 以正确转义 Windows 反斜杠 (避免 \U, \N 等被解释为 Unicode 转义)
    datas_str = ",\n        ".join(
        f"        ({repr(path)}, {repr(dest)})"
        for path, dest in datas
    )

    hidden_str = ",\n        ".join(
        f"        {repr(mod)}"
        for mod in hidden_imports_list
    )

    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    [{repr(script_path)}],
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
    name={repr(target_name)},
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
    output_dir: str,
) -> int:
    """运行 PyInstaller 编译指定目标。"""
    build_dir = get_build_dir()
    spec_file = generate_spec(target_name, script_path, build_dir, output_dir=output_dir)

    pyinstaller_cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--noconfirm",
        "--distpath", output_dir,
        spec_file,
    ]

    result = subprocess.run(pyinstaller_cmd, cwd=get_project_root())
    return result.returncode


def build_linux(build_dir: str) -> bool:
    """编译 Linux 版本。"""
    print("\n" + "=" * 50)
    print("  编译 Linux 版本")
    print("=" * 50)

    project_root = get_project_root()

    print("\n[1/3] 编译 ai-review...")
    rc = run_pyinstaller(
        "ai-review",
        os.path.join(project_root, "src", "hooks", "pre_commit.py"),
        output_dir=os.path.join(build_dir, "linux"),
    )
    print(f"ai-review: {'OK' if rc == 0 else 'FAIL'}")

    print("[2/3] 编译 ai-message...")
    rc = run_pyinstaller(
        "ai-message",
        os.path.join(project_root, "src", "hooks", "prepare_commit_msg.py"),
        output_dir=os.path.join(build_dir, "linux"),
    )
    print(f"ai-message: {'OK' if rc == 0 else 'FAIL'}")

    print("[3/3] 编译 installer...")
    install_src = os.path.join(project_root, "src", "tools", "deploy.py")
    rc = run_pyinstaller(
        "installer",
        install_src,
        output_dir=os.path.join(build_dir, "linux"),
    )
    print(f"installer: {'OK' if rc == 0 else 'FAIL'}")

    return rc == 0


def build_windows(build_dir: str) -> bool:
    """编译 Windows 版本。"""
    print("\n" + "=" * 50)
    print("  编译 Windows 版本")
    print("=" * 50)

    project_root = get_project_root()

    print("\n[1/3] 编译 ai-review...")
    rc = run_pyinstaller(
        "ai-review",
        os.path.join(project_root, "src", "hooks", "pre_commit.py"),
        output_dir=os.path.join(build_dir, "windows"),
    )
    print(f"ai-review.exe: {'OK' if rc == 0 else 'FAIL'}")

    print("[2/3] 编译 ai-message...")
    rc = run_pyinstaller(
        "ai-message",
        os.path.join(project_root, "src", "hooks", "prepare_commit_msg.py"),
        output_dir=os.path.join(build_dir, "windows"),
    )
    print(f"ai-message.exe: {'OK' if rc == 0 else 'FAIL'}")

    print("[3/3] 编译 installer...")
    install_src = os.path.join(project_root, "src", "tools", "deploy.py")
    rc = run_pyinstaller(
        "installer",
        install_src,
        output_dir=os.path.join(build_dir, "windows"),
    )
    print(f"installer.exe: {'OK' if rc == 0 else 'FAIL'}")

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


def build_current_system() -> bool:
    """编译当前系统的版本。"""
    current_platform = get_target_platform()
    print(f"\n当前平台: {current_platform}")

    build_dir = get_build_dir()
    ensure_dirs(build_dir)

    if current_platform == "linux":
        return build_linux(build_dir)
    elif current_platform == "windows":
        return build_windows(build_dir)
    elif current_platform == "macos":
        return build_macos(build_dir)
    else:
        print(f"警告: 未知平台 {current_platform}")
        return False


def build_single(target: str) -> bool:
    """编译指定平台的版本。

    Args:
        target: 目标平台 (linux/windows/macos)

    Returns:
        是否成功
    """
    build_dir = get_build_dir()
    ensure_dirs(build_dir)

    if target == "linux":
        return build_linux(build_dir)
    elif target == "windows":
        return build_windows(build_dir)
    elif target == "macos":
        return build_macos(build_dir)
    else:
        print(f"警告: 未知平台 {target}")
        return False


def build_all() -> bool:
    """编译当前系统可用的全部目标。

    Windows 上编译 windows, Linux 上编译 linux, macOS 上编译 macos。
    跨平台编译需要额外工具 (wine / docker),不支持时跳过。
    """
    return build_current_system()


def clean_builds() -> None:
    """清理构建产物。"""
    build_dir = get_build_dir()

    if not os.path.exists(build_dir):
        print("构建目录不存在, 无需清理。")
        return

    keep_dirs = {"venv"}
    keep_patterns = {"build.sh", "build.bat", "build.py", "requirements.txt"}
    targets = ["linux", "windows", "macos"]

    for item in os.listdir(build_dir):
        if item in keep_dirs or item in keep_patterns:
            continue
        path = os.path.join(build_dir, item)
        if item in targets and os.path.isdir(path):
            shutil.rmtree(path)
            print(f"  [OK] 清理: {path}")
        elif item.endswith(".spec"):
            os.remove(path)
            print(f"  [OK] 清理: {path}")

    print("清理完成。")


def show_output(build_dir: str) -> None:
    """显示已构建的文件。"""
    print("\n构建产物:")
    current_platform = get_target_platform()
    output_dir = os.path.join(build_dir, current_platform)
    if os.path.exists(output_dir):
        for f in os.listdir(output_dir):
            path = os.path.join(output_dir, f)
            size = os.path.getsize(path)
            print(f"  {f} ({size / 1024 / 1024:.1f} MB)")


def main() -> int:
    """主入口。"""
    parser = argparse.ArgumentParser(
        description="AI Git Hooks 构建工具",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default="build",
        choices=["build", "clean", "linux", "windows", "macos", "all"],
        help="""操作:
  build     - 根据当前平台编译 (默认)
  windows   - 编译 Windows 版本
  linux     - 编译 Linux 版本
  macos     - 编译 macOS 版本
  all       - 编译当前系统可用的全部目标
  clean     - 清理构建产物""",
    )

    args = parser.parse_args()

    if args.target == "clean":
        clean_builds()
        return 0

    if args.target == "build":
        success = build_current_system()
    elif args.target == "all":
        success = build_all()
    else:
        success = build_single(args.target)

    if success:
        show_output(get_build_dir())
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
