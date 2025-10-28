# 理解自动 API 文档

## 📋 学习目标
- 理解 FastAPI 自动生成 API 文档的原理
- 熟练使用 Swagger UI 和 ReDoc
- 学会在文档中测试 API
- 了解如何自定义 API 文档信息

## 🎯 前置知识
- 已完成 [第一个应用](02_第一个应用.md)
- 了解基本的 HTTP 请求概念

## 📚 FastAPI 文档系统

FastAPI 最强大的功能之一就是**自动生成 API 文档**。这得益于它基于 OpenAPI 规范的设计。

### 什么是 OpenAPI？
OpenAPI（以前称为 Swagger）是一个标准的 API 文档规范，它：
- 定义了 RESTful API 的标准格式
- 支持自动生成交互式文档
- 被广泛采用和支持

## 🎨 两种文档界面

### 1. Swagger UI (推荐)

**访问地址**：http://127.0.0.1:8000/docs

Swagger UI 是一个功能丰富的交互式 API 文档界面：

**主要功能：**
- 📖 **查看所有 API 端点**：清晰的列表展示
- 🧪 **在线测试**：直接在浏览器中测试 API
- 📝 **查看详细信息**：参数、响应格式、状态码等
- 🔍 **搜索功能**：快速找到需要的 API
- 📱 **响应式设计**：支持移动设备

**界面介绍：**
```
┌─────────────────────────────────────┐
│  FastAPI - 我的第一个 API v1.0.0    │
├─────────────────────────────────────┤
│  [GET] /                            │
│  [GET] /hello                       │
│  [GET] /hello/{name}                │
│  [GET] /users/{user_id}             │
├─────────────────────────────────────┤
│  点击展开查看详细信息                 │
└─────────────────────────────────────┘
```

### 2. ReDoc

**访问地址**：http://127.0.0.1:8000/redoc

ReDoc 提供了更加简洁、现代的三栏式布局：

**特点：**
- 🎨 **美观的界面**：现代化的设计风格
- 📖 **清晰的文档结构**：左侧导航，中间内容，右侧示例
- 📱 **移动友好**：在各种设备上都有良好体验
- 🔍 **快速导航**：易于浏览和查找信息

## 🧪 在文档中测试 API

### 测试 GET 请求

1. 打开 http://127.0.0.1:8000/docs
2. 找到你想要测试的 API（如 `/hello/{name}`）
3. 点击展开该 API
4. 点击 "Try it out" 按钮
5. 填入参数值
6. 点击 "Execute" 执行请求

**示例测试 `/hello/{name}`：**
```
参数：name = "张三"
点击 Execute
预期响应：
{
  "message": "你好，张三！"
}
```

### 理解响应信息

执行测试后，你会看到：

```
Server response
Code: 200
Details:
Response body
{
  "message": "你好，张三！"
}

Response headers
content-type: application/json
...
```

**重要信息说明：**
- **Code**: HTTP 状态码（200 表示成功）
- **Response body**: 服务器返回的 JSON 数据
- **Response headers**: 响应头信息

## 🔧 自定义 API 文档

你可以通过修改 FastAPI 实例来自定义文档信息：

```python
from fastapi import FastAPI

app = FastAPI(
    title="我的学习 API",
    description="这是一个用于学习 FastAPI 的 API 项目",
    version="1.0.0",
    docs_url="/docs",           # Swagger UI 地址
    redoc_url="/redoc",         # ReDoc 地址
    openapi_url="/openapi.json" # OpenAPI 规范文件地址
)
```

### 添加更多元数据

```python
app = FastAPI(
    title="用户管理系统 API",
    description="""
    这是一个用户管理系统的 API 接口文档。

    ## 功能特性
    * 用户注册和登录
    * 用户信息管理
    * 权限控制

    ## 使用说明
    1. 首先查看 `/health` 检查服务状态
    2. 然后使用 `/users` 相关接口
    """,
    version="2.0.0",
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "API 支持",
        "url": "http://www.example.com/support",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT 许可证",
        "url": "https://opensource.org/licenses/MIT",
    },
)
```

## 📝 文档字符串的重要性

FastAPI 会自动读取函数的文档字符串（docstring）来生成 API 文档：

```python
@app.get("/users/{user_id}")
async def get_user(user_id: int):
    """
    获取用户信息

    - **user_id**: 用户的唯一标识符

    返回指定用户的详细信息，包括姓名、年龄等。

    如果用户不存在，返回 404 错误。
    """
    # 实现代码...
```

**最佳实践：**
- 使用清晰的中文描述
- 说明参数的用途和类型
- 描述返回值的格式
- 说明可能的错误情况

## 🎯 实际应用示例

让我们创建一个更完整的示例，展示文档功能：

```python
from fastapi import FastAPI
from typing import Optional

app = FastAPI(
    title="图书管理 API",
    description="一个简单的图书管理系统接口",
    version="1.0.0"
)

# 模拟数据库
books = {
    1: {"title": "Python 编程", "author": "张三", "price": 59.9},
    2: {"title": "FastAPI 入门", "author": "李四", "price": 49.9},
    3: {"title": "Web 开发实战", "author": "王五", "price": 69.9}
}

@app.get("/")
async def root():
    """
    API 根路径

    返回 API 的基本信息和使用说明
    """
    return {
        "message": "欢迎使用图书管理 API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/books")
async def get_books(limit: Optional[int] = None):
    """
    获取图书列表

    - **limit**: 可选参数，限制返回的图书数量

    返回所有图书的信息，或者指定数量的图书
    """
    if limit:
        return {"books": list(books.values())[:limit]}
    return {"books": list(books.values())}

@app.get("/books/{book_id}")
async def get_book(book_id: int):
    """
    获取指定图书信息

    - **book_id**: 图书的唯一标识符

    返回指定图书的详细信息。如果图书不存在，返回 404 错误。
    """
    if book_id not in books:
        return {"error": "图书未找到"}, 404

    return {"book": books[book_id]}
```

访问 `/docs` 查看这个完整示例的文档效果！

## 🚀 禁用文档

在生产环境中，你可能想要禁用 API 文档：

```python
app = FastAPI(
    docs_url=None,    # 禁用 Swagger UI
    redoc_url=None    # 禁用 ReDoc
)
```

## ✅ 练习

1. **基础练习**：为之前创建的计算器 API 添加详细的文档字符串

2. **进阶练习**：创建一个学生管理 API，包含：
   - 获取所有学生列表
   - 根据学号获取学生信息
   - 根据专业筛选学生
   - 为每个接口编写详细的文档字符串

3. **挑战练习**：自定义你的 API 文档信息，包括：
   - 详细的描述
   - 联系信息
   - 许可证信息

## 🔍 常见问题

### Q: 为什么我的文档没有显示中文？
A: 确保你的文件使用 UTF-8 编码，并且文档字符串使用中文。

### Q: 可以自定义文档的样式吗？
A: 可以通过自定义静态文件来替换默认的文档界面，但这需要额外配置。

### Q: 文档更新有延迟吗？
A: 没有延迟！每次你修改代码并重新加载后，文档会立即更新。

## 🎉 总结

通过本节学习，你已经掌握：
- ✅ 理解 FastAPI 自动文档系统
- ✅ 熟练使用 Swagger UI 和 ReDoc
- ✅ 在文档中测试 API
- ✅ 自定义 API 文档信息
- ✅ 编写有效的文档字符串

## 🚀 下一步

现在你了解了 API 文档，让我们深入学习 [GET 请求的各种用法](../02_GET_请求详解/01_简单GET请求.md)！

---

**💡 小贴士**：良好的文档是高质量 API 的重要组成部分。养成编写清晰文档字符串的习惯！