# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

这是一个 FastAPI 学习项目，用于学习和实践 FastAPI 框架的各种功能和最佳实践。

## 开发环境设置

### Python 虚拟环境
- 使用 conda 创建和管理虚拟环境
- 虚拟环境目录名：`.venv`
- 如果 conda 不可用，则使用 pip 进行依赖管理

### 基础目录结构
```
fastapi_learn/
├── .venv/              # Python 虚拟环境
├── scripts/            # 运行和调试脚本
├── logs/               # 日志文件输出目录
├── docs/               # 正式文档
├── discuss/            # 讨论和评审文档
├── main.py             # 主应用入口（保持简洁）
└── CLAUDE.md           # 本文件
```

## 开发规范

### 代码质量工具
- **Lint**: ruff
- **Format**: black
- **Type Check**: mypy
- **Import Sorting**: isort
- **Pre-commit**: 统一使用 pre-commit 管理代码质量

### 运行和调试
- 所有运行和调试操作必须使用 `scripts/` 目录下的 `.sh` 脚本
- 不要直接使用 `python`、`pip` 等命令
- 所有脚本执行前必须先配置日志输出到 `logs/` 目录

### 代码架构原则
- Python 文件不超过 300 行
- 每层文件夹文件不超过 8 个
- 使用强类型数据结构定义
- 避免使用未经结构化定义的 dict

### Git 提交规范
- 使用 Conventional Commits 规范
- 格式：`feat(scope): 描述` 或 `fix(scope): 描述`
- 示例：`feat(api): 添加用户认证端点`

## 常用命令

### 环境管理
```bash
# 创建虚拟环境（使用 conda）
conda create -n .venv python=3.11
conda activate .venv

# 或者使用 venv
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
```

### 依赖管理
```bash
# 安装依赖
pip install fastapi uvicorn
pip install -r requirements.txt

# 开发依赖
pip install ruff black mypy isort pre-commit
```

### 开发服务器
```bash
# 运行开发服务器
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 代码质量检查
```bash
# 代码格式化
black .
isort .

# 代码检查
ruff check .
mypy .

# 运行所有检查
pre-commit run --all-files
```

## API 文档
运行服务器后，可通过以下地址访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc