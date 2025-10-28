# 第一个 FastAPI 应用示例
from fastapi import FastAPI

# 创建 FastAPI 应用实例
app = FastAPI(
    title="我的第一个 API",
    description="这是一个学习 FastAPI 的示例应用",
    version="1.0.0"
)

# 根路径路由
@app.get("/")
async def root():
    """
    根路径，返回欢迎信息
    """
    return {"message": "Hello, FastAPI!"}

# 简单的问候路由
@app.get("/hello")
async def say_hello():
    """
    返回中文问候
    """
    return {"message": "你好，世界！"}

# 带参数的路由
@app.get("/hello/{name}")
async def say_hello_to(name: str):
    """
    向指定的人问好
    """
    return {"message": f"你好，{name}！"}

# 用户信息路由
@app.get("/users/{user_id}")
async def get_user(user_id: int):
    """
    获取用户信息（模拟）
    """
    users = {
        1: {"name": "张三", "age": 25},
        2: {"name": "李四", "age": 30},
        3: {"name": "王五", "age": 28}
    }

    if user_id in users:
        return {"user_id": user_id, **users[user_id]}
    else:
        return {"error": "用户未找到"}

# 当前时间路由
from datetime import datetime

@app.get("/time")
async def get_current_time():
    """
    获取当前时间
    """
    now = datetime.now()
    return {
        "current_time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "timestamp": now.timestamp()
    }

# 计算器路由
@app.get("/calculate/{a}/{b}")
async def calculate(a: int, b: int, operation: str = "add"):
    """
    简单的计算器
    支持加法(add)、减法(subtract)、乘法(multiply)、除法(divide)
    """
    if operation == "add":
        result = a + b
    elif operation == "subtract":
        result = a - b
    elif operation == "multiply":
        result = a * b
    elif operation == "divide":
        if b == 0:
            return {"error": "除数不能为零"}
        result = a / b
    else:
        return {"error": "不支持的操作"}

    return {
        "operation": operation,
        "a": a,
        "b": b,
        "result": result
    }

# 健康检查路由
@app.get("/health")
async def health_check():
    """
    健康检查端点
    """
    return {"status": "健康", "code": 200}

# 启动命令：
# uvicorn hello_world:app --reload