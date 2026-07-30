@echo off
:: AI Git Hooks 构建脚本 (Windows)
:: 用法: build.bat [linux|windows|all|clean]

setlocal enabledelayedexpansion

set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..

cd /d "%PROJECT_ROOT%"

echo 准备构建环境...
pip install -q pyinstaller requests pyyaml >nul 2>&1

if "%~1"=="" (
    set TARGET=auto
) else (
    set TARGET=%~1
)

if "%TARGET%"=="clean" (
    python src/tools/cross_compile.py clean
    goto :end
)

if "%TARGET%"=="auto" (
    python src/tools/cross_compile.py windows
) else if "%TARGET%"=="windows" (
    python src/tools/cross_compile.py windows
) else if "%TARGET%"=="linux" (
    echo 在 Windows 上编译 Linux 需要 Docker。
    echo 请安装 Docker Desktop 并重试: https://www.docker.com/products/docker-desktop/
    exit /b 1
) else if "%TARGET%"=="all" (
    python src/tools/cross_compile.py windows
) else (
    echo 用法: build.bat [linux|windows|all|clean]
    exit /b 1
)

:end
echo 构建完成。
