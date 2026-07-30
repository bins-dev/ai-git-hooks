#!/usr/bin/env python3
"""构建脚本。

用法:
    ./build.sh              # 构建当前平台
    ./build.sh linux        # 构建 Linux 版本
    ./build.sh windows      # 构建 Windows 版本
    ./build.sh all          # 构建所有平台
    ./build.sh clean        # 清理构建产物
"""

import sys
import os

# 切换到项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)

# 从项目根目录导入
sys.path.insert(0, PROJECT_ROOT)

from src.tools.cross_compile import clean_builds, build_all, build_single, show_output


def main() -> int:
    """主入口。"""
    target = sys.argv[1] if len(sys.argv) > 1 else "auto"

    if target == "clean":
        clean_builds()
        return 0

    if target == "all":
        success = build_all()
        if success:
            show_output(os.path.join(PROJECT_ROOT, "build"))
        return 0 if success else 1

    return 0 if build_single(target) else 0


if __name__ == "__main__":
    sys.exit(main())
