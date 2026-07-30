#!/bin/bash
# AI Git Hooks - 构建脚本
# 用法: ./build.sh          # 根据当前系统编译
#       ./build.sh clean    # 清理构建产物

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# 安装依赖
install_deps() {
    echo "检查依赖..."
    pip install -q pyinstaller requests pyyaml
    echo "依赖检查完成。"
}

# 构建当前系统
build_current() {
    echo ""
    echo "============================================"
    echo "  构建当前系统"
    echo "============================================"
    cd "$PROJECT_ROOT"
    python src/tools/cross_compile.py
}

# 清理构建
clean_build() {
    cd "$PROJECT_ROOT"
    python src/tools/cross_compile.py clean
    echo "构建目录已清理。"
}

case "${1:-build}" in
    clean)
        clean_build
        ;;
    build|"")
        install_deps
        build_current
        ;;
    *)
        echo "用法: $0 [build|clean]"
        echo ""
        echo "  build  - 根据当前系统编译 (默认)"
        echo "  clean  - 清理构建产物"
        exit 1
        ;;
esac
