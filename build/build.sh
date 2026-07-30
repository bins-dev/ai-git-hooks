#!/bin/bash
# AI Git Hooks 构建脚本
# 用法: ./build.sh [linux|windows|all|clean]
#
# Linux 上编译 Windows: 需要 wine + 交叉编译工具
# Windows 上编译 Linux: 需要 Docker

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

# 构建指定平台
build_target() {
    local target="$1"
    echo ""
    echo "============================================"
    echo "  构建 $target 版本"
    echo "============================================"

    cd "$PROJECT_ROOT"
    python src/tools/cross_compile.py "$target"
}

# 清理构建
clean_build() {
    cd "$PROJECT_ROOT"
    python src/tools/cross_compile.py clean
    cd build
    rm -rf ai-message ai-review installer
    echo "构建目录已清理。"
}

# 检查当前系统
current_system() {
    case "$(uname)" in
        Linux) echo "linux" ;;
        Darwin) echo "macos" ;;
        MINGW*|MSYS*) echo "windows" ;;
        *) echo "unknown" ;;
    esac
}

# 检查是否有交叉编译工具
has_cross_compiler() {
    local target="$1"
    local system
    system=$(current_system)

    if [ "$system" = "$target" ]; then
        return 0
    fi

    case "$system-$target" in
        linux-windows)
            # 检查 wine
            if command -v wine >/dev/null 2>&1; then
                return 0
            fi
            ;;
        windows-linux)
            # 检查 Docker
            if command -v docker >/dev/null 2>&1; then
                return 0
            fi
            ;;
    esac

    return 1
}

# 主流程

case "${1:-auto}" in
    clean)
        clean_build
        ;;
    linux|windows|macos|all)
        install_deps
        build_target "$1"
        ;;
    auto)
        system=$(current_system)
        install_deps
        echo "当前系统: $system"
        build_target "$system"
        ;;
    *)
        echo "用法: $0 [linux|windows|macos|all|clean|auto]"
        echo ""
        echo "  linux    编译 Linux 版本"
        echo "  windows  编译 Windows 版本"
        echo "  macos    编译 macOS 版本"
        echo "  all      编译所有平台"
        echo "  clean    清理构建产物"
        echo "  auto     根据当前系统编译 (默认)"
        exit 1
        ;;
esac
