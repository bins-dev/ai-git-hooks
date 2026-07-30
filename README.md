# AI Git Hooks

基于本地 LLM 的 Git 钩子工具,在 `git commit` 时自动完成:

- **pre-commit**: AI 代码审查 (Code Review)
- **prepare-commit-msg**: AI 自动生成提交信息 (Commit Message)

支持 Ollama、vLLM 等 OpenAI 兼容 API,所有数据在本地闭环。

---

## 项目结构

```
├── src/             # 纯 Python 源码
│   ├── config/      # 配置文件
│   │   └── ai-tools.conf
│   ├── version.py   # 版本控制
│   ├── prompts/     # System Prompts
│   │   ├── ai-review.md    # 代码审查提示词
│   │   └── ai-message.md    # 提交信息提示词
│   ├── core/        # 核心模块
│   │   ├── config.py     # 统一配置管理
│   │   ├── git_utils.py  # Git 工具函数
│   │   ├── api_client.py # LLM API 客户端
│   │   └── prompts.py    # Prompt 管理器
│   │   ├── hooks/       # Git 钩子
│   │   │   ├── pre_commit.py       # pre-commit 钩子 (代码审查)
│   │   │   └── prepare_commit_msg.py # prepare-commit-msg 钩子 (提交信息)
│   ├── tools/       # 工具
│   │   ├── deploy.py       # 安装/部署工具
│   │   └── cross_compile.py# 交叉编译工具
│   └── cli.py       # 命令行入口
├── build/           # 构建配置与脚本
│   ├── build.sh        # Linux/Mac 构建脚本
│   ├── build.bat       # Windows 构建脚本
│   ├── ai-review.spec  # PyInstaller 配置
│   ├── ai-message.spec
│   ├── installer.spec
│   └── requirements.txt
├── dist/            # 构建输出 (gitignore)
│   └── linux/
│       ├── ai-review
│       ├── ai-message
│       └── installer
└── README.md
```

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r build/requirements.txt
```

### 2. 配置

编辑 `src/config/ai-tools.conf`:

```yaml
# 全局开关
enable: true

# AI 模型配置
model_name: "Qwen3.6-35B-A3B-AWQ"
api_base_url: "http://localhost:8000/v1"
api_token: "sk-xxxx"

# 监控的文件类型
file_types:
  - "*.py"
  - "*.js"
  - "*.ts"

# 功能开关
review_enable: true
message_enable: true
```

### 3. 编译

```bash
# Linux/Mac
./build/build.sh

# Windows
build\build.bat
```

编译产物在 `build/linux/dist/`(或 `build/windows/dist/`)。

---

## 安装到 Git 仓库

### Linux/Mac

```bash
cp build/linux/dist/ai-review <repo>/.git/hooks/ai-tools/
cp build/linux/dist/ai-message <repo>/.git/hooks/ai-tools/
cp src/config/ai-tools.conf <repo>/.git/hooks/ai-tools/
cp src/prompts/ai-review.md <repo>/.git/hooks/ai-tools/
cp src/prompts/ai-message.md <repo>/.git/hooks/ai-tools/

# 创建钩子
echo '#!/bin/sh
exec "$(dirname "$0")/ai-tools/ai-review" "$@"' > <repo>/.git/hooks/pre-commit
chmod +x <repo>/.git/hooks/pre-commit

echo '#!/bin/sh
exec "$(dirname "$0")/ai-tools/ai-message" "$@"' > <repo>/.git/hooks/prepare-commit-msg
chmod +x <repo>/.git/hooks/prepare-commit-msg
```

### 或使用部署工具

```bash
python src/cli.py install
```

---

## 命令行

```bash
# 安装 hooks
python src/cli.py install

# 卸载 hooks
python src/cli.py uninstall

# 编译 Linux 版本
python src/cli.py build --platform linux

# 编译 Windows 版本
python src/cli.py build --platform windows
```

---

## 交叉编译

本系统支持跨平台编译二进制可执行文件:

| 当前系统 | 目标系统 | 要求 |
|---------|---------|------|
| Linux   | Linux   | 无额外工具 |
| Linux   | Windows | wine |
| Windows | Windows | 无额外工具 |
| macOS   | macOS   | 无额外工具 |

### Linux 编译 Windows

```bash
# 安装 wine
sudo apt install wine64

# 编译
./build/build.sh windows
```

### Windows 编译 Linux

```bash
# 需要 Docker Desktop
# 通过 Docker 容器编译
docker run --rm -v "$(pwd)":/app python:3.11 python /app/src/tools/cross_compile.py linux
```

---

## 配置说明

配置文件 `src/config/ai-tools.conf` 支持以下选项:

| 选项 | 默认值 | 说明 |
|------|--------|------|
| `enable` | true | 全局总开关: false=完全禁用所有功能 |
| `model_name` | "" | 使用的 LLM 模型名 |
| `api_base_url` | "" | AI 服务地址 |
| `api_token` | "" | API Token |
| `file_types` | 常见后缀 | 监控的文件类型 |
| `review_enable` | true | 代码审查开关 |
| `message_enable` | true | 提交信息生成开关 |

**关系**: `enable` 是全局总开关, 关闭后所有功能均不可用。开启时, `review_enable` 和 `message_enable` 分别独立控制各自功能。

---

## 自定义 Prompt

修改对应文件即可:

- `src/prompts/ai-review.md` - 代码审查规则
- `src/prompts/ai-message.md` - 提交信息规范

安装后文件会复制到 `.git/hooks/ai-tools/`,可直接修改。

---

## License

MIT
