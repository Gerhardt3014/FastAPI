# 安装 FastAPI

## 📋 学习目标
- 学会安装 FastAPI 和相关依赖
- 理解虚拟环境的重要性
- 成功运行第一个 FastAPI 应用

## 🎯 前置知识
- 基本的 Python 语法
- 了解命令行操作

## 📦 什么是 FastAPI？

FastAPI 是一个现代、快速（高性能）的 Python Web 框架，用于构建 API。它的主要特点：
- **快速**：非常高的性能，与 NodeJS 和 Go 相当
- **快速编码**：将开发速度提高约 200％ 到 300％
- **更少的 bug**：减少约 40％ 的人为错误
- **直观**：强大的编辑器支持，自动补全
- **简单**：易于学习和使用

## 🔧 安装步骤

### 步骤 1：创建 Conda 环境

Conda 环境可以隔离项目依赖，避免不同项目之间的冲突，并且提供了更好的包管理。

```bash
# 创建项目文件夹
mkdir fastapi_project
cd fastapi_project

# 创建并激活 conda 环境（如果还没有创建）
conda create -n fast_api python=3.9 -y
conda activate fast_api
```

**提示**：激活 conda 环境后，你会看到命令行前面有 `(fast_api)` 标记。

**优势**：Conda 环境相比 venv 有以下优点：
- 更好的包管理和依赖解析
- 可以安装非 Python 包
- 跨平台兼容性更好
- 环境管理更稳定

### 步骤 2：安装 FastAPI

FastAPI 需要两个主要包：
- `fastapi`：核心框架
- `uvicorn`：ASGI 服务器，用于运行应用

```bash
# 使用 conda 安装 FastAPI 和 Uvicorn
conda install -c conda-forge fastapi uvicorn -y
```

**说明**：我们使用 `-c conda-forge` 参数从 conda-forge 频道安装，这个频道通常有更新版本的包。

### 步骤 3：验证安装

让我们检查一下是否安装成功：

```bash
# 查看 FastAPI 版本
python -c "import fastapi; print(fastapi.__version__)"

# 查看 Uvicorn 版本
python -c "import uvicorn; print(uvicorn.__version__)"
```

如果看到版本号输出，说明安装成功了！

## 🚀 可选：安装开发依赖

为了更好的开发体验，建议安装以下工具：

```bash
# 使用 conda 安装开发工具
conda install -c conda-forge black ruff mypy isort -y
```

这些工具的作用：
- `black`：代码格式化
- `ruff`：代码检查
- `mypy`：类型检查
- `isort`：导入排序

**替代方案**：如果 conda-forge 中没有某些包，可以使用 pip 在 conda 环境中安装：
```bash
# 如果 conda 安装失败，可以回退到 pip
pip install black ruff mypy isort
```

## 📁 项目结构

创建以下项目结构：

```
fastapi_project/
├── main.py             # 主应用文件
├── environment.yml     # Conda 环境文件
└── README.md          # 项目说明
```

### 创建 environment.yml

```bash
# 生成 conda 环境文件
conda env export > environment.yml
```

`environment.yml` 内容应该类似：
```yaml
name: fast_api
channels:
  - conda-forge
  - defaults
dependencies:
  - python=3.9
  - fastapi
  - uvicorn
  - black
  - ruff
  - mypy
  - isort
  - pip
  - pip:
    # 如果有 conda 中没有的包，可以在这里添加
```

**优势**：使用 `environment.yml` 比 `requirements.txt` 更好，因为它：
- 完整记录了 conda 环境
- 包含了 Python 版本信息
- 支持混合使用 conda 和 pip 包
- 更容易重现相同的环境

## 🎉 安装完成！

恭喜！你已经成功安装了 FastAPI。现在让我们创建第一个应用。

## 🔍 常见问题

### Q: 为什么要用 Conda 环境？
A: Conda 环境可以：
- 隔离不同项目的依赖
- 避免全局 Python 环境污染
- 便于项目部署和分享
- 更好的包管理和依赖解析
- 支持非 Python 包的安装

### Q: 安装速度很慢怎么办？
A: 可以尝试：
```bash
# 使用国内镜像源（清华大学）
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge/

# 然后重新安装
conda install fastapi uvicorn -y
```

### Q: 如何更新 FastAPI？
A:
```bash
conda update fastapi uvicorn
```

### Q: 卸载怎么操作？
A:
```bash
conda remove fastapi uvicorn
```

### Q: 如何复制环境到其他地方？
A:
```bash
# 导出环境
conda env export > environment.yml

# 在新环境中创建
conda env create -f environment.yml
```

## ✅ 检查清单

在继续之前，请确认：
- [ ] 已创建并激活 conda 环境 (fast_api)
- [ ] 已安装 FastAPI 和 Uvicorn
- [ ] 能够查看 FastAPI 版本号
- [ ] 项目目录结构已创建
- [ ] 已创建 environment.yml 文件

## 🚀 下一步

安装完成后，让我们开始 [创建第一个 FastAPI 应用](02_第一个应用.md)！

---

**💡 小贴士**：如果在安装过程中遇到问题，不要慌张。大多数问题都可以通过重新创建虚拟环境来解决。记住，遇到问题是学习过程中的正常现象！