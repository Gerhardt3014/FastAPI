# FastAPI 学习项目

这是一个系统学习 FastAPI 的项目，包含详细的教程文档和实践代码。

## 📚 项目结构

```
fastapi_learn/
├── docs_learn/              # 学习文档
│   ├── 01_环境搭建与入门/
│   │   ├── 01_安装 FastAPI.md
│   │   ├── 02_第一个应用.md
│   │   ├── 03_API文档介绍.md
│   │   └── code_examples/
│   │       └── hello_world.py
│   ├── 02_GET_请求详解/
│   │   ├── 01_简单GET请求.md
│   │   ├── 02_路径参数.md
│   │   ├── 03_查询参数.md
│   │   ├── 04_数据验证.md
│   │   └── code_examples/
│   ├── 03_POST_请求详解/
│   │   ├── 01_简单POST请求.md
│   │   ├── 02_请求体处理.md
│   │   ├── 03_Pydantic模型.md
│   │   ├── 04_表单数据.md
│   │   ├── 05_文件上传.md
│   │   └── code_examples/
│   ├── 04_其他HTTP方法/
│   ├── 05_进阶功能/
│   └── 06_实战项目/
├── environment.yml           # Conda 环境配置
└── README.md

```

## 🚀 快速开始

### 1. 创建 Conda 环境

```bash
conda env create -f environment.yml
conda activate fast_api
```

### 2. 运行示例应用

```bash
cd docs_learn/01_环境搭建与入门/code_examples
uvicorn hello_world:app --reload
```

### 3. 访问 API

- API 文档: http://127.0.0.1:8000/docs
- ReDoc 文档: http://127.0.0.1:8000/redoc

## 📖 学习路径

1. **环境搭建与入门** - 安装 FastAPI，创建第一个应用
2. **GET 请求详解** - 学习 GET 请求处理
3. **POST 请求详解** - 学习 POST 请求和数据模型
4. **其他 HTTP 方法** - PUT、DELETE、PATCH 方法
5. **进阶功能** - 中间件、依赖注入、错误处理
6. **实战项目** - 完整的 CRUD API 系统

## 🛠️ 技术栈

- FastAPI
- Uvicorn
- Pydantic
- SQLAlchemy (实战项目)
- Python 3.9

## 📝 许可证

MIT License

## 👤 作者

Gerhardt3014

