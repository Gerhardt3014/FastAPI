# PUT 方法详解

## 📋 学习目标
- 理解 PUT 方法的概念和用途
- 掌握在 FastAPI 中使用 PUT 方法
- 学会实现完整的资源更新功能
- 了解 PUT 与 PATCH 的区别

## 🎯 前置知识
- 已完成 [POST 请求详解](../03_POST_请求详解/)
- 了解 RESTful API 的基本概念

## 🤔 什么是 PUT 方法？

PUT 方法用于**完全替换**资源，主要特点：

- **幂等性**：多次执行结果相同
- **完整性**：提供完整的资源数据
- **替换性**：完全替换现有资源
- **创建性**：如果资源不存在，可以创建

**PUT vs PATCH vs POST：**
| 方法 | 用途 | 幂等性 | 数据完整性 |
|------|------|--------|------------|
| POST | 创建资源 | 否 | 部分 |
| PUT | 完整更新/替换 | 是 | 完整 |
| PATCH | 部分更新 | 是 | 部分 |

**使用场景：**
- 更新用户完整信息
- 替换整个配置文件
- 更新产品详细信息
- 完整替换文档内容

## 🚀 基本 PUT 方法使用

### 简单资源更新

```python
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, Dict

app = FastAPI()

# 模拟数据库
users_db = {
    1: {
        "id": 1,
        "username": "zhangsan",
        "email": "zhangsan@example.com",
        "full_name": "张三",
        "age": 25,
        "city": "北京",
        "is_active": True
    },
    2: {
        "id": 2,
        "username": "lisi",
        "email": "lisi@example.com",
        "full_name": "李四",
        "age": 30,
        "city": "上海",
        "is_active": True
    }
}

class UserUpdate(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: str
    full_name: str
    age: int = Field(..., ge=13, le=120)
    city: str
    is_active: bool = True

@app.put("/users/{user_id}")
async def update_user(user_id: int, user_data: UserUpdate):
    """
    完全更新用户信息
    """
    # 检查用户是否存在
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    # 检查用户名是否被其他用户使用
    for uid, user in users_db.items():
        if uid != user_id and user["username"] == user_data.username:
            raise HTTPException(
                status_code=409,
                detail="用户名已被使用"
            )

    # 完全替换用户数据
    users_db[user_id] = {
        "id": user_id,
        **user_data.dict()
    }

    return {
        "message": "用户信息更新成功",
        "user": users_db[user_id]
    }
```

### 创建或更新资源

```python
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: str
    full_name: str
    age: int = Field(..., ge=13, le=120)
    city: str
    is_active: bool = True

@app.put("/users/{user_id}", response_model=dict)
async def create_or_update_user(user_id: int, user_data: UserCreate):
    """
    创建或更新用户（如果不存在则创建）
    """
    # 检查用户名是否已被使用
    for uid, user in users_db.items():
        if uid != user_id and user["username"] == user_data.username:
            raise HTTPException(
                status_code=409,
                detail="用户名已被使用"
            )

    is_new = user_id not in users_db

    # 创建或更新用户
    users_db[user_id] = {
        "id": user_id,
        **user_data.dict()
    }

    status_code = status.HTTP_201_CREATED if is_new else status.HTTP_200_OK
    action = "创建" if is_new else "更新"

    return {
        "message": f"用户{action}成功",
        "user": users_db[user_id],
        "is_new_user": is_new
    }, status_code
```

## 🎨 复杂 PUT 操作

### 嵌套资源更新

```python
from typing import List, Dict, Any
from pydantic import BaseModel, validator

class Address(BaseModel):
    street: str
    city: str
    state: Optional[str] = None
    country: str
    postal_code: str

class ContactInfo(BaseModel):
    email: str
    phone: Optional[str] = None
    address: Optional[Address] = None

class UserProfile(BaseModel):
    username: str
    contact_info: ContactInfo
    bio: Optional[str] = None
    interests: List[str] = []
    social_links: Dict[str, str] = {}

# 模拟用户资料数据库
user_profiles_db = {
    1: {
        "username": "zhangsan",
        "contact_info": {
            "email": "zhangsan@example.com",
            "phone": "13800138000",
            "address": {
                "street": "朝阳区建国路88号",
                "city": "北京",
                "country": "中国",
                "postal_code": "100020"
            }
        },
        "bio": "软件开发工程师",
        "interests": ["编程", "阅读", "旅游"],
        "social_links": {
            "github": "zhangsan",
            "twitter": "@zhangsan"
        }
    }
}

@app.put("/users/{user_id}/profile")
async def update_user_profile(user_id: int, profile: UserProfile):
    """
    更新用户完整资料
    """
    if user_id not in user_profiles_db:
        raise HTTPException(
            status_code=404,
            detail="用户资料未找到"
        )

    # 验证邮箱格式
    import re
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, profile.contact_info.email):
        raise HTTPException(
            status_code=400,
            detail="邮箱格式无效"
        )

    # 完全替换用户资料
    user_profiles_db[user_id] = profile.dict()

    return {
        "message": "用户资料更新成功",
        "user_id": user_id,
        "profile": user_profiles_db[user_id]
    }
```

### 配置文件更新

```python
class DatabaseConfig(BaseModel):
    host: str = Field(..., min_length=1)
    port: int = Field(..., ge=1, le=65535)
    database: str
    username: str
    password: str
    ssl_mode: str = Field("require", regex=r"^(disable|allow|prefer|require)$")
    max_connections: int = Field(10, ge=1, le=100)

class AppConfig(BaseModel):
    app_name: str = Field(..., min_length=1)
    debug: bool = False
    database: DatabaseConfig
    redis_url: str
    log_level: str = Field("INFO", regex=r"^(DEBUG|INFO|WARNING|ERROR)$")
    secret_key: str = Field(..., min_length=32)

# 模拟配置
app_configs_db = {
    "production": {
        "app_name": "MyApp",
        "debug": False,
        "database": {
            "host": "prod-db.example.com",
            "port": 5432,
            "database": "myapp_prod",
            "username": "app_user",
            "password": "secure_password",
            "ssl_mode": "require",
            "max_connections": 20
        },
        "redis_url": "redis://prod-redis.example.com:6379",
        "log_level": "WARNING",
        "secret_key": "very_secure_secret_key_for_production"
    }
}

@app.put("/config/{environment}")
async def update_app_config(environment: str, config: AppConfig):
    """
    更新应用配置
    """
    allowed_environments = ["development", "staging", "production"]
    if environment not in allowed_environments:
        raise HTTPException(
            status_code=400,
            detail=f"无效的环境。允许的环境: {', '.join(allowed_environments)}"
        )

    # 验证数据库连接配置
    if environment == "production" and config.debug:
        raise HTTPException(
            status_code=400,
            detail="生产环境不能启用调试模式"
        )

    # 完全替换配置
    app_configs_db[environment] = config.dict()

    return {
        "message": f"{environment} 环境配置更新成功",
        "environment": environment,
        "config": app_configs_db[environment],
        "updated_at": datetime.now()
    }
```

## 🎯 实际应用示例

### 产品信息更新

```python
from typing import List, Optional
from decimal import Decimal

class ProductVariant(BaseModel):
    sku: str
    name: str
    price: Decimal = Field(..., gt=0)
    compare_price: Optional[Decimal] = Field(None, gt=0)
    inventory: int = Field(..., ge=0)
    weight: Optional[Decimal] = Field(None, gt=0)
    attributes: Dict[str, str] = {}

class ProductUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=10, max_length=2000)
    handle: str = Field(..., regex=r'^[a-z0-9-]+$')
    category: str
    tags: List[str] = Field(default=[], max_items=10)
    variants: List[ProductVariant] = Field(..., min_items=1)
    seo_title: Optional[str] = Field(None, max_length=60)
    seo_description: Optional[str] = Field(None, max_length=160)
    status: str = Field("draft", regex=r"^(draft|active|archived)$")

    @validator('variants')
    def unique_skus(cls, v):
        skus = [variant.sku for variant in v]
        if len(skus) != len(set(skus)):
            raise ValueError('SKU 必须唯一')
        return v

# 模拟产品数据库
products_db = {
    1: {
        "id": 1,
        "title": "笔记本电脑",
        "description": "高性能笔记本电脑",
        "handle": "laptop-pro",
        "category": "电子产品",
        "tags": ["电脑", "笔记本"],
        "variants": [
            {
                "sku": "LAPTOP-001",
                "name": "8GB RAM 版本",
                "price": "4999.99",
                "inventory": 10
            }
        ],
        "status": "active"
    }
}

@app.put("/products/{product_id}")
async def update_product(product_id: int, product_data: ProductUpdate):
    """
    完全更新产品信息
    """
    if product_id not in products_db:
        raise HTTPException(
            status_code=404,
            detail="产品未找到"
        )

    # 检查 handle 是否已被其他产品使用
    for pid, product in products_db.items():
        if pid != product_id and product["handle"] == product_data.handle:
            raise HTTPException(
                status_code=409,
                detail="产品句柄已被使用"
            )

    # 更新产品
    products_db[product_id] = {
        "id": product_id,
        **product_data.dict()
    }

    # 计算统计信息
    total_inventory = sum(int(variant.inventory) for variant in product_data.variants)
    price_range = {
        "min": min(float(variant.price) for variant in product_data.variants),
        "max": max(float(variant.price) for variant in product_data.variants)
    }

    return {
        "message": "产品更新成功",
        "product": products_db[product_id],
        "statistics": {
            "total_variants": len(product_data.variants),
            "total_inventory": total_inventory,
            "price_range": price_range
        }
    }
```

### 文档内容更新

```python
class DocumentContent(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    summary: Optional[str] = Field(None, max_length=500)
    author: str
    category: str
    tags: List[str] = Field(default=[], max_items=10)
    metadata: Dict[str, Any] = {}

# 模拟文档数据库
documents_db = {
    1: {
        "id": 1,
        "title": "API 设计指南",
        "content": "这是一个关于 API 设计的文档...",
        "summary": "RESTful API 设计最佳实践",
        "author": "技术团队",
        "category": "技术文档",
        "tags": ["API", "设计", "REST"],
        "metadata": {
            "version": "1.0",
            "language": "zh-CN"
        },
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-15T10:30:00Z"
    }
}

@app.put("/documents/{document_id}")
async def update_document(document_id: int, document: DocumentContent):
    """
    完全更新文档内容
    """
    if document_id not in documents_db:
        raise HTTPException(
            status_code=404,
            detail="文档未找到"
        )

    # 保存旧版本（模拟版本控制）
    old_document = documents_db[document_id].copy()

    # 完全替换文档内容
    documents_db[document_id] = {
        **document.dict(),
        "id": document_id,
        "updated_at": datetime.now().isoformat(),
        "version": old_document.get("metadata", {}).get("version", "1.0") + 0.1
    }

    return {
        "message": "文档更新成功",
        "document": documents_db[document_id],
        "changes": {
            "previous_version": old_document.get("metadata", {}).get("version", "1.0"),
            "new_version": documents_db[document_id]["metadata"]["version"],
            "updated_at": documents_db[document_id]["updated_at"]
        }
    }
```

## 🔧 PUT 方法最佳实践

### 验证和错误处理

```python
from fastapi import HTTPException, status
from pydantic import ValidationError

@app.put("/users/{user_id}")
async def safe_update_user(user_id: int, user_data: UserUpdate):
    """
    安全的用户更新，包含完整验证
    """
    try:
        # 1. 检查资源是否存在
        if user_id not in users_db:
            raise HTTPException(
                status_code=404,
                detail=f"用户 ID {user_id} 未找到"
            )

        # 2. 业务逻辑验证
        existing_user = users_db[user_id]

        # 检查用户名唯一性
        for uid, user in users_db.items():
            if uid != user_id and user["username"] == user_data.username:
                raise HTTPException(
                    status_code=409,
                    detail=f"用户名 '{user_data.username}' 已被使用"
                )

        # 3. 额外业务规则
        if user_data.age < 18 and user_data.city == "酒吧街":
            raise HTTPException(
                status_code=400,
                detail="未成年人不能注册酒吧街地址"
            )

        # 4. 执行更新
        users_db[user_id] = {
            "id": user_id,
            **user_data.dict()
        }

        # 5. 记录更新日志（实际应用中）
        print(f"用户 {user_id} 信息已更新")

        return {
            "message": "用户信息更新成功",
            "user": users_db[user_id],
            "updated_fields": list(user_data.dict().keys())
        }

    except ValidationError as e:
        raise HTTPException(
            status_code=422,
            detail=f"数据验证失败: {e}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"更新失败: {str(e)}"
        )
```

### 条件更新

```python
from fastapi import Header

@app.put("/users/{user_id}")
async def conditional_update_user(
    user_id: int,
    user_data: UserUpdate,
    if_match: Optional[str] = Header(None)
):
    """
    条件更新 - 使用 ETag 进行乐观锁控制
    """
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户未找到")

    # 生成 ETag（基于用户数据的哈希）
    import hashlib
    user_json = str(users_db[user_id]).encode()
    current_etag = f'"{hashlib.md5(user_json).hexdigest()}"'

    # 检查 ETag
    if if_match and if_match != current_etag:
        raise HTTPException(
            status_code=412,
            detail="资源已被修改，请重新获取最新版本"
        )

    # 执行更新
    users_db[user_id] = {
        "id": user_id,
        **user_data.dict()
    }

    # 生成新的 ETag
    new_user_json = str(users_db[user_id]).encode()
    new_etag = f'"{hashlib.md5(new_user_json).hexdigest()}"'

    from fastapi import Response
    return {
        "message": "用户更新成功",
        "user": users_db[user_id]
    }, {
        "ETag": new_etag
    }
```

## 🧪 测试 PUT 方法

### 使用 curl 测试

```bash
# 基本更新
curl -X PUT "http://127.0.0.1:8000/users/1" \
     -H "Content-Type: application/json" \
     -d '{
       "username": "zhangsan_updated",
       "email": "zhangsan_new@example.com",
       "full_name": "张三",
       "age": 26,
       "city": "上海",
       "is_active": true
     }'

# 创建新资源（如果ID不存在）
curl -X PUT "http://127.0.0.1:8000/users/999" \
     -H "Content-Type: application/json" \
     -d '{
       "username": "newuser",
       "email": "newuser@example.com",
       "full_name": "新用户",
       "age": 25,
       "city": "深圳",
       "is_active": true
     }'

# 条件更新
curl -X PUT "http://127.0.0.1:8000/users/1" \
     -H "Content-Type: application/json" \
     -H "If-Match: \"abc123\"" \
     -d '{
       "username": "zhangsan",
       "email": "zhangsan@example.com",
       "full_name": "张三",
       "age": 25,
       "city": "北京",
       "is_active": true
     }'
```

### 使用 Python requests 测试

```python
import requests
import json

# 更新用户
update_data = {
    "username": "updated_user",
    "email": "updated@example.com",
    "full_name": "更新的用户",
    "age": 30,
    "city": "广州",
    "is_active": True
}

response = requests.put(
    "http://127.0.0.1:8000/users/1",
    json=update_data
)

print(f"状态码: {response.status_code}")
print(f"响应: {response.json()}")

# 检查是否创建新用户
response = requests.put(
    "http://127.0.0.1:8000/users/999",
    json=update_data
)

if response.status_code == 201:
    print("新用户创建成功")
else:
    print("用户更新失败")
```

## ✅ 练习

### 练习 1：实现完整的文章管理系统
```python
# 实现以下功能：
# PUT /articles/{id} - 完整更新文章
# PUT /articles/{id}/metadata - 更新文章元数据
# PUT /authors/{id} - 更新作者信息
# PUT /categories/{id} - 更新分类信息
```

### 练习 2：实现库存管理系统
```python
# 实现以下功能：
# PUT /products/{id} - 更新产品信息
# PUT /inventory/{product_id} - 更新库存信息
# PUT /warehouses/{id} - 更新仓库信息
# PUT /suppliers/{id} - 更新供应商信息
```

### 练习 3：实现配置管理系统
```python
# 实现以下功能：
# PUT /config/{service} - 更新服务配置
# PUT /config/{service}/{environment} - 更新环境配置
# PUT /features/{feature} - 更新功能开关
# PUT /permissions/{role} - 更新角色权限
```

## 🔍 常见问题

### Q: PUT 和 PATCH 的区别？
A: PUT 完全替换资源，PATCH 部分更新。PUT 需要完整数据，PATCH 只需要更新的字段。

### Q: PUT 方法可以创建资源吗？
A: 可以，如果资源不存在，PUT 可以创建新资源。但通常 POST 更适合创建操作。

### Q: 如何处理部分更新？
A: 使用 PATCH 方法，或者在 PUT 中提供完整的资源数据。

### Q: PUT 方法需要幂等性吗？
A: 是的，PUT 方法必须是幂等的，多次执行应该产生相同结果。

### Q: 如何实现乐观锁？
A: 使用 ETag 或版本号，在请求头中发送当前版本，服务器验证后再更新。

## 🎉 总结

通过本节学习，你已经掌握：
- ✅ 理解 PUT 方法的概念和用途
- ✅ 实现基本的资源更新功能
- ✅ 处理创建或更新场景
- ✅ 复杂嵌套资源的更新
- ✅ 验证和错误处理
- ✅ 条件更新和乐观锁
- ✅ 实际业务场景应用

## 🚀 下一步

现在你掌握了 PUT 方法，让我们学习 [DELETE 方法的使用](02_DELETE方法.md)！

---

**💡 小贴士**：PUT 方法适合完整的资源更新。记住要保持幂等性，每次相同请求应该产生相同结果。在实际应用中，合理使用验证和错误处理可以大大提高 API 的可靠性！