# 简单 POST 请求

## 📋 学习目标
- 理解 POST 请求的基本概念和用途
- 掌握创建简单的 POST 路由
- 学会接收和处理客户端数据
- 理解 POST 与 GET 的区别

## 🎯 前置知识
- 已完成 [GET 请求详解](../02_GET_请求详解/)
- 了解基本的 HTTP 方法概念

## 🤔 什么是 POST 请求？

POST 请求是 HTTP 协议中用于**提交数据**的方法，主要用于：

- **创建资源**：在服务器上创建新资源
- **提交数据**：发送表单数据
- **上传文件**：上传文件到服务器
- **复杂查询**：发送复杂的查询参数
- **修改状态**：改变服务器状态

**POST 与 GET 的区别：**
| 特性 | GET | POST |
|------|-----|------|
| 用途 | 获取数据 | 提交数据 |
| 参数位置 | URL 中 | 请求体中 |
| 数据大小 | 有限制 | 无限制 |
| 安全性 | 不安全（URL 可见） | 相对安全 |
| 缓存 | 可缓存 | 不可缓存 |
| 幂等性 | 幂等 | 非幂等 |

## 🚀 创建简单的 POST 路由

### 基础 POST 请求

```python
from fastapi import FastAPI

app = FastAPI()

# 最简单的 POST 请求
@app.post("/items")
async def create_item():
    return {"message": "物品创建成功"}

# 接收简单数据
@app.post("/hello")
async def say_hello():
    return {"message": "你好，收到你的 POST 请求！"}
```

### 接收 JSON 数据

```python
from pydantic import BaseModel
from typing import Optional

class Item(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    tax: Optional[float] = None

@app.post("/items")
async def create_item(item: Item):
    """
    创建一个新物品
    """
    return {
        "message": "物品创建成功",
        "received_data": item.dict(),
        "item_id": 123  # 模拟生成的 ID
    }

# 简化的数据模型
class User(BaseModel):
    username: str
    email: str
    age: int

@app.post("/users")
async def create_user(user: User):
    """
    创建新用户
    """
    return {
        "message": f"用户 {user.username} 创建成功",
        "user_info": user.dict()
    }
```

## 📦 Pydantic 模型详解

Pydantic 是 FastAPI 默认使用的数据验证库，它提供：
- **类型验证**：自动验证数据类型
- **数据转换**：自动转换数据类型
- **默认值**：支持字段默认值
- **可选字段**：支持可选字段

### 常用数据类型

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class Product(BaseModel):
    id: Optional[int] = None  # 可选字段，有默认值
    name: str = Field(..., description="产品名称")  # 必填字段，带描述
    price: float = Field(gt=0, description="价格必须大于0")  # 带验证
    tags: List[str] = []  # 字符串列表，默认为空列表
    created_at: Optional[datetime] = None  # 可选的日期时间

    class Config:
        schema_extra = {
            "example": {
                "name": "笔记本电脑",
                "price": 5999.99,
                "tags": ["电子产品", "电脑"]
            }
        }

@app.post("/products")
async def create_product(product: Product):
    """
    创建新产品
    """
    if not product.id:
        product.id = 1001  # 模拟生成 ID

    return {
        "message": "产品创建成功",
        "product": product.dict()
    }
```

## 🎯 实际应用示例

### 用户注册系统

```python
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

# 注意：使用 EmailStr 需要安装 email-validator
# conda install -c conda-forge email-validator -y

class UserRegistration(BaseModel):
    username: str = Field(..., min_length=3, max_length=20, description="用户名")
    email: EmailStr  # 自动验证邮箱格式
    password: str = Field(..., min_length=6, description="密码至少6位")
    full_name: Optional[str] = None
    age: int = Field(..., ge=13, le=120, description="年龄必须在13-120之间")
    agree_terms: bool = Field(..., description="必须同意服务条款")

@app.post("/register")
async def register_user(user: UserRegistration):
    """
    用户注册接口
    """
    # 模拟数据库操作
    user_id = 1001
    created_at = datetime.now()

    return {
        "message": "注册成功",
        "user_id": user_id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "age": user.age,
        "created_at": created_at,
        "status": "active"
    }

# 登录接口
class UserLogin(BaseModel):
    username: str
    password: str
    remember_me: bool = False

@app.post("/login")
async def login_user(login_data: UserLogin):
    """
    用户登录接口
    """
    # 模拟验证逻辑
    if login_data.username == "admin" and login_data.password == "123456":
        return {
            "message": "登录成功",
            "access_token": "fake_token_here",
            "token_type": "bearer",
            "expires_in": 3600,
            "remember_me": login_data.remember_me
        }
    else:
        return {"error": "用户名或密码错误"}, 401
```

### 创建博客文章

```python
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class BlogPost(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=10)
    summary: Optional[str] = None
    tags: List[str] = []
    is_published: bool = False
    category_id: int

@app.post("/posts")
async def create_post(post: BlogPost):
    """
    创建新的博客文章
    """
    post_id = len(posts) + 1  # 模拟生成 ID
    created_at = datetime.now()

    new_post = {
        "id": post_id,
        **post.dict(),
        "created_at": created_at,
        "updated_at": created_at,
        "views": 0
    }

    posts.append(new_post)

    return {
        "message": "文章创建成功",
        "post": new_post
    }

# 模拟数据库
posts = []

@app.post("/posts/{post_id}/comments")
async def create_comment(post_id: int, comment: dict):
    """
    为文章添加评论
    """
    comment_data = {
        "id": 1,
        "post_id": post_id,
        "content": comment.get("content", ""),
        "author": comment.get("author", "匿名用户"),
        "created_at": datetime.now()
    }

    return {
        "message": "评论添加成功",
        "comment": comment_data
    }
```

### 订单系统

```python
from pydantic import BaseModel
from typing import List, Optional
from decimal import Decimal

class OrderItem(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)
    price: Decimal = Field(..., gt=0)

class CreateOrder(BaseModel):
    customer_name: str
    customer_email: str
    shipping_address: str
    items: List[OrderItem]
    notes: Optional[str] = None

@app.post("/orders")
async def create_order(order: CreateOrder):
    """
    创建新订单
    """
    # 计算订单总额
    total_amount = sum(item.quantity * item.price for item in order.items)

    order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}"

    return {
        "message": "订单创建成功",
        "order_id": order_id,
        "customer": {
            "name": order.customer_name,
            "email": order.customer_email
        },
        "items": [item.dict() for item in order.items],
        "total_amount": float(total_amount),
        "status": "pending",
        "created_at": datetime.now()
    }
```

## 🧪 测试 POST 请求

### 使用 API 文档测试

1. 启动服务器：`uvicorn main:app --reload`
2. 访问：http://127.0.0.1:8000/docs
3. 找到你的 POST 接口
4. 点击 "Try it out"
5. 在请求体中输入 JSON 数据
6. 点击 "Execute"

### 使用 curl 测试

```bash
# 基本 POST 请求
curl -X POST "http://127.0.0.1:8000/users" \
     -H "Content-Type: application/json" \
     -d '{
       "username": "张三",
       "email": "zhangsan@example.com",
       "age": 25
     }'

# 创建文章
curl -X POST "http://127.0.0.1:8000/posts" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "我的第一篇博客",
       "content": "这是博客文章的内容...",
       "tags": ["编程", "学习"],
       "is_published": true,
       "category_id": 1
     }'

# 美化输出
curl -X POST "http://127.0.0.1:8000/users" \
     -H "Content-Type: application/json" \
     -d '{"username": "李四", "email": "lisi@example.com", "age": 30}' \
     | python -m json.tool
```

### 使用 Python requests 测试

```python
import requests
import json

# 创建用户
user_data = {
    "username": "王五",
    "email": "wangwu@example.com",
    "age": 28
}

response = requests.post(
    "http://127.0.0.1:8000/users",
    json=user_data,
    headers={"Content-Type": "application/json"}
)

print(f"状态码: {response.status_code}")
print(f"响应: {response.json()}")
```

## 🔧 响应状态码

POST 请求常用的状态码：

```python
from fastapi import status, HTTPException

@app.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(user: User):
    """
    创建用户 - 成功时返回 201 状态码
    """
    return {"message": "用户创建成功", "user_id": 123}

@app.post("/users")
async def create_user_with_validation(user: User):
    """
    带验证的用户创建
    """
    # 模拟检查用户名是否已存在
    if user.username == "admin":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在"
        )

    return {"message": "用户创建成功"}

@app.post("/upload")
async def upload_data():
    """
    上传数据 - 接受但处理中
    """
    return {"message": "数据已接收，正在处理中"}, status.HTTP_202_ACCEPTED
```

## ✅ 练习

### 练习 1：创建留言板系统
```python
# 实现以下接口：
POST /messages              # 创建留言
POST /messages/{id}/replies # 回复留言
POST /messages/{id}/likes   # 点赞留言
```

### 练习 2：创建投票系统
```python
# 实现以下接口：
POST /polls                 # 创建投票
POST /polls/{id}/options    # 添加投票选项
POST /polls/{id}/vote       # 投票
```

### 练习 3：创建购物车系统
```python
# 实现以下接口：
POST /cart/items            # 添加商品到购物车
POST /cart/checkout         # 结算
POST /orders                # 创建订单
```

## 🔍 常见问题

### Q: POST 请求的数据大小有限制吗？
A: 理论上没有限制，但实际中会受到服务器配置和内存的限制。

### Q: 如何处理文件上传？
A: 使用 `File` 和 `UploadFile`，我们会在后续章节详细讲解。

### Q: Pydantic 模型中的字段如何设置默认值？
A: 直接在字段定义时赋值即可：
```python
class Item(BaseModel):
    name: str
    description: str = "默认描述"
    price: float = 0.0
```

### Q: 如何验证数据格式？
A: 使用 Pydantic 的验证器：
```python
from pydantic import validator

class User(BaseModel):
    password: str

    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('密码至少6位')
        return v
```

## 🎉 总结

通过本节学习，你已经掌握：
- ✅ 理解 POST 请求的概念和用途
- ✅ 创建简单的 POST 路由
- ✅ 使用 Pydantic 模型接收数据
- ✅ 数据验证和类型转换
- ✅ 实际应用场景
- ✅ 测试 POST 请求的方法
- ✅ 设置合适的响应状态码

## 🚀 下一步

现在你掌握了基础的 POST 请求，让我们深入学习 [请求体处理](02_请求体处理.md)！

---

**💡 小贴士**：POST 请求是 Web 应用的核心，大多数的用户交互都通过 POST 完成。记住，好的数据验证是安全 API 的基础！