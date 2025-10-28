# 简单 GET 请求

## 📋 学习目标
- 理解 GET 请求的基本概念和用途
- 掌握创建简单 GET 路由的方法
- 学会返回不同类型的数据
- 理解 HTTP 状态码的使用

## 🎯 前置知识
- 已完成 [环境搭建与入门](../01_环境搭建与入门/02_第一个应用.md)
- 了解基本的 HTTP 概念

## 🤔 什么是 GET 请求？

GET 请求是 HTTP 协议中最常用的方法之一，主要用于：

- **获取数据**：从服务器获取资源
- **查询信息**：根据条件查询数据
- **浏览页面**：访问网页内容
- **只读操作**：不会修改服务器数据

**特点：**
- 参数通过 URL 传递
- 可以被缓存
- 可以被收藏为书签
- 有长度限制
- 安全（不修改服务器状态）

## 🚀 创建简单的 GET 路由

### 基础示例

```python
from fastapi import FastAPI

app = FastAPI()

# 最简单的 GET 路由
@app.get("/")
async def home():
    return {"message": "欢迎来到我的 API"}

# 返回字符串
@app.get("/hello")
async def hello():
    return "Hello, World!"

# 返回数字
@app.get("/number")
async def get_number():
    return 42

# 返回布尔值
@app.get("/status")
async def status():
    return True
```

### 返回复杂数据

```python
from typing import Dict, List

@app.get("/user")
async def get_user():
    return {
        "id": 1,
        "name": "张三",
        "age": 25,
        "email": "zhangsan@example.com",
        "is_active": True
    }

@app.get("/users")
async def get_users():
    return [
        {"id": 1, "name": "张三", "age": 25},
        {"id": 2, "name": "李四", "age": 30},
        {"id": 3, "name": "王五", "age": 28}
    ]

@app.get("/product")
async def get_product():
    return {
        "id": 101,
        "name": "Python 编程书籍",
        "price": 59.99,
        "tags": ["编程", "Python", "入门"],
        "in_stock": True,
        "description": {
            "short": "适合初学者的 Python 编程书籍",
            "long": "这是一本详细的 Python 编程入门书籍..."
        }
    }
```

## 📊 数据类型转换

FastAPI 会自动将 Python 数据类型转换为 JSON：

```python
@app.get("/data-types")
async def show_data_types():
    return {
        "string": "这是字符串",
        "integer": 123,
        "float": 3.14,
        "boolean": True,
        "null": None,
        "list": [1, 2, 3, "四", "五"],
        "nested": {
            "level1": {
                "level2": "深层嵌套数据"
            }
        }
    }
```

## 🎨 自定义响应

### 设置不同的 HTTP 状态码

```python
from fastapi import FastAPI, status

app = FastAPI()

# 成功响应（默认 200）
@app.get("/success")
async def success():
    return {"message": "操作成功"}

# 明确设置状态码
@app.get("/created", status_code=status.HTTP_201_CREATED)
async def created():
    return {"message": "资源创建成功"}

# 无内容响应
@app.get("/no-content", status_code=status.HTTP_204_NO_CONTENT)
async def no_content():
    return None  # 返回 None 表示没有内容

# 自定义状态码
@app.get("/custom", status_code=202)
async def custom_status():
    return {"message": "请求已接受，正在处理中"}
```

### 返回错误响应

```python
from fastapi import FastAPI, HTTPException

app = FastAPI()

@app.get("/error")
async def trigger_error():
    raise HTTPException(
        status_code=400,
        detail="请求参数有误",
        headers={"X-Error": "Bad Request"}
    )

@app.get("/not-found")
async def not_found():
    raise HTTPException(
        status_code=404,
        detail="资源未找到"
    )

@app.get("/server-error")
async def server_error():
    raise HTTPException(
        status_code=500,
        detail="服务器内部错误"
    )
```

## 🎯 实际应用示例

### 获取系统信息

```python
import psutil
import platform
from datetime import datetime

@app.get("/system/info")
async def get_system_info():
    """
    获取系统信息
    """
    return {
        "系统": {
            "平台": platform.system(),
            "版本": platform.version(),
            "架构": platform.architecture()[0],
            "处理器": platform.processor()
        },
        "Python": {
            "版本": platform.python_version(),
            "实现": platform.python_implementation()
        },
        "内存": {
            "总量": f"{psutil.virtual_memory().total // (1024**3)} GB",
            "可用": f"{psutil.virtual_memory().available // (1024**3)} GB",
            "使用率": f"{psutil.virtual_memory().percent}%"
        },
        "时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

@app.get("/health")
async def health_check():
    """
    健康检查端点
    """
    return {
        "status": "健康",
        "timestamp": datetime.now().isoformat(),
        "uptime": "运行正常",
        "version": "1.0.0"
    }
```

### 模拟数据服务

```python
from typing import List, Dict

# 模拟数据库
students_db = [
    {"id": 1, "name": "张三", "age": 20, "grade": "大二", "major": "计算机科学"},
    {"id": 2, "name": "李四", "age": 21, "grade": "大三", "major": "软件工程"},
    {"id": 3, "name": "王五", "age": 19, "grade": "大一", "major": "人工智能"},
    {"id": 4, "name": "赵六", "age": 22, "grade": "大四", "major": "数据科学"}
]

@app.get("/students")
async def get_all_students() -> List[Dict]:
    """获取所有学生信息"""
    return {"students": students_db, "total": len(students_db)}

@app.get("/students/count")
async def get_students_count():
    """获取学生总数"""
    return {"count": len(students_db)}

@app.get("/students/stats")
async def get_students_stats():
    """获取学生统计信息"""
    majors = {}
    ages = []

    for student in students_db:
        major = student["major"]
        majors[major] = majors.get(major, 0) + 1
        ages.append(student["age"])

    return {
        "总人数": len(students_db),
        "专业分布": majors,
        "平均年龄": sum(ages) / len(ages),
        "最小年龄": min(ages),
        "最大年龄": max(ages)
    }
```

## 🧪 测试 GET 请求

### 使用浏览器
直接在浏览器地址栏输入 URL：
- http://127.0.0.1:8000/students
- http://127.0.0.1:8000/system/info

### 使用 curl 命令
```bash
# 基本请求
curl http://127.0.0.1:8000/hello

# 获取详细响应信息
curl -v http://127.0.0.1:8000/hello

# 只获取响应头
curl -I http://127.0.0.1:8000/hello

# 美化 JSON 输出
curl http://127.0.0.1:8000/students | python -m json.tool
```

### 使用 API 文档
访问 http://127.0.0.1:8000/docs，在线测试你的 API！

## ✅ 练习

### 练习 1：创建个人信息 API
```python
# 创建以下路由：
# GET /profile - 返回你的个人信息
# GET /profile/education - 返回教育背景
# GET /profile/skills - 返回技能列表
# GET /profile/contact - 返回联系方式
```

### 练习 2：创建天气 API
```python
# 模拟天气数据，创建以下路由：
# GET /weather/current - 获取当前天气
# GET /weather/forecast - 获取天气预报
# GET /weather/cities - 获取支持的城市列表
```

### 练习 3：创建图书 API
```python
# 创建图书管理的路由：
# GET /books - 获取所有图书
# GET /books/featured - 获取推荐图书
# GET /books/categories - 获取图书分类
# GET /books/stats - 获取图书统计信息
```

## 🔍 常见问题

### Q: GET 请求的 URL 长度限制是多少？
A: 不同浏览器有不同的限制，通常在 2048 字符左右。如果需要传递大量数据，应该使用 POST 请求。

### Q: 什么时候应该使用不同的 HTTP 状态码？
A:
- 200：请求成功
- 201：资源创建成功
- 204：请求成功但无返回内容
- 400：客户端请求错误
- 404：资源未找到
- 500：服务器内部错误

### Q: 如何返回 HTML 内容？
A: 可以直接返回 HTML 字符串，但更好的方式是使用 FastAPI 的 HTMLResponse：
```python
from fastapi.responses import HTMLResponse

@app.get("/html", response_class=HTMLResponse)
async def get_html():
    return "<h1>Hello, HTML!</h1>"
```

## 🎉 总结

通过本节学习，你已经掌握：
- ✅ 理解 GET 请求的基本概念
- ✅ 创建简单的 GET 路由
- ✅ 返回各种类型的数据
- ✅ 设置 HTTP 状态码
- ✅ 处理错误响应
- ✅ 测试 GET 请求的方法

## 🚀 下一步

现在你掌握了基础的 GET 请求，让我们学习 [路径参数的使用](02_路径参数.md)！

---

**💡 小贴士**：GET 请求是 API 的基础，多练习创建不同类型的 GET 路由，熟悉返回不同格式的数据。记住，好的 API 应该有清晰的路径和有意义的返回数据！