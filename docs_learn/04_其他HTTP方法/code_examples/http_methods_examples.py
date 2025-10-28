"""
FastAPI HTTP 方法综合示例
展示 PUT、DELETE、PATCH 等方法的完整用法
"""

from fastapi import FastAPI, HTTPException, status, Query, Header
from pydantic import BaseModel, Field, validator, EmailStr
from typing import Optional, Dict, List, Any, Union
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
import hashlib
import json

app = FastAPI(
    title="HTTP 方法示例 API",
    description="演示 FastAPI 中 PUT、DELETE、PATCH 等方法的用法",
    version="1.0.0"
)

# ============ 数据模型定义 ============

class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"

class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=50)
    age: int = Field(..., ge=13, le=120)
    city: str
    bio: Optional[str] = Field(None, max_length=500)
    is_active: bool = True

class UserCreate(UserBase):
    pass

class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=20)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=50)
    age: Optional[int] = Field(None, ge=13, le=120)
    city: Optional[str] = None
    bio: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None

class UserPartialUpdate(BaseModel):
    """支持部分更新的用户模型"""
    username: Optional[str] = Field(None, min_length=3, max_length=20)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=50)
    age: Optional[int] = Field(None, ge=13, le=120)
    city: Optional[str] = None
    bio: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None

class ProductStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DRAFT = "draft"
    ARCHIVED = "archived"

class Product(BaseModel):
    id: int
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=10, max_length=2000)
    price: Decimal = Field(..., gt=0)
    inventory: int = Field(..., ge=0)
    category: str
    status: ProductStatus = ProductStatus.ACTIVE
    tags: List[str] = Field(default=[], max_items=10)
    created_at: datetime
    updated_at: datetime

class ProductUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=10, max_length=2000)
    price: Optional[Decimal] = Field(None, gt=0)
    inventory: Optional[int] = Field(None, ge=0)
    category: Optional[str] = None
    status: Optional[ProductStatus] = None
    tags: Optional[List[str]] = Field(None, max_items=10)

# ============ 模拟数据库 ============

# 用户数据库
users_db = {
    1: {
        "id": 1,
        "username": "zhangsan",
        "email": "zhangsan@example.com",
        "full_name": "张三",
        "age": 25,
        "city": "北京",
        "bio": "软件开发工程师",
        "is_active": True,
        "status": UserStatus.ACTIVE,
        "created_at": datetime(2024, 1, 1),
        "updated_at": datetime(2024, 1, 1)
    },
    2: {
        "id": 2,
        "username": "lisi",
        "email": "lisi@example.com",
        "full_name": "李四",
        "age": 30,
        "city": "上海",
        "bio": "产品经理",
        "is_active": True,
        "status": UserStatus.ACTIVE,
        "created_at": datetime(2024, 1, 2),
        "updated_at": datetime(2024, 1, 2)
    },
    3: {
        "id": 3,
        "username": "wangwu",
        "email": "wangwu@example.com",
        "full_name": "王五",
        "age": 28,
        "city": "广州",
        "bio": "UI设计师",
        "is_active": True,
        "status": UserStatus.ACTIVE,
        "created_at": datetime(2024, 1, 3),
        "updated_at": datetime(2024, 1, 3)
    }
}

# 产品数据库
products_db = {
    1: Product(
        id=1,
        title="高性能笔记本电脑",
        description="这款笔记本电脑配备了最新的处理器和独立显卡",
        price=Decimal("5999.99"),
        inventory=50,
        category="电子产品",
        status=ProductStatus.ACTIVE,
        tags=["电脑", "笔记本", "办公"],
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1)
    ),
    2: Product(
        id=2,
        title="无线机械键盘",
        description="舒适的机械键盘，支持无线连接",
        price=Decimal("299.99"),
        inventory=100,
        category="电子产品",
        status=ProductStatus.ACTIVE,
        tags=["键盘", "机械键盘", "无线"],
        created_at=datetime(2024, 1, 2),
        updated_at=datetime(2024, 1, 2)
    )
}

# 软删除的用户
soft_deleted_users = {}

# ============ PUT 方法示例 ============

@app.put("/users/{user_id}")
async def update_user(user_id: int, user_data: UserUpdate):
    """
    完全更新用户信息 - PUT 方法示例
    """
    # 检查用户是否存在
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    # 检查用户名唯一性
    if user_data.username:
        for uid, user in users_db.items():
            if uid != user_id and user["username"] == user_data.username:
                raise HTTPException(
                    status_code=409,
                    detail="用户名已被使用"
                )

    # 获取当前用户信息
    current_user = users_db[user_id]

    # 完全替换用户数据（只更新提供的字段）
    updated_user = current_user.copy()
    update_data = user_data.dict(exclude_unset=True)

    for field, value in update_data.items():
        updated_user[field] = value

    # 更新时间戳
    updated_user["updated_at"] = datetime.now()
    users_db[user_id] = updated_user

    return {
        "message": "用户信息完全更新成功",
        "user": updated_user,
        "updated_fields": list(update_data.keys())
    }

@app.put("/users/{user_id}/create-or-update")
async def create_or_update_user(user_id: int, user_data: UserCreate):
    """
    创建或更新用户 - PUT 方法的创建能力
    """
    is_new = user_id not in users_db

    # 检查用户名唯一性
    for uid, user in users_db.items():
        if uid != user_id and user["username"] == user_data.username:
            raise HTTPException(
                status_code=409,
                detail="用户名已被使用"
            )

    # 创建或更新用户
    user_dict = user_data.dict()
    user_dict.update({
        "id": user_id,
        "status": UserStatus.ACTIVE,
        "created_at": datetime.now() if is_new else users_db[user_id]["created_at"],
        "updated_at": datetime.now()
    })

    users_db[user_id] = user_dict

    status_code = status.HTTP_201_CREATED if is_new else status.HTTP_200_OK
    action = "创建" if is_new else "更新"

    return {
        "message": f"用户{action}成功",
        "user": users_db[user_id],
        "is_new_user": is_new
    }, status_code

@app.put("/products/{product_id}")
async def update_product(product_id: int, product_data: ProductUpdate):
    """
    更新产品信息
    """
    if product_id not in products_db:
        raise HTTPException(
            status_code=404,
            detail="产品未找到"
        )

    product = products_db[product_id]
    update_data = product_data.dict(exclude_unset=True)

    # 更新产品属性
    for field, value in update_data.items():
        setattr(product, field, value)

    product.updated_at = datetime.now()

    return {
        "message": "产品更新成功",
        "product": product.dict(),
        "updated_fields": list(update_data.keys())
    }

# ============ DELETE 方法示例 ============

@app.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    force: bool = Query(False, description="强制删除，跳过确认"),
    soft: bool = Query(True, description="软删除，默认启用")
):
    """
    删除用户 - 支持硬删除和软删除
    """
    # 检查用户是否存在
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    user = users_db[user_id]

    # 检查是否可以删除
    if user["username"] == "admin" and not force:
        raise HTTPException(
            status_code=403,
            detail="不能删除管理员账户，如需删除请使用 force=true"
        )

    if soft:
        # 软删除
        soft_deleted_users[user_id] = {
            **user,
            "deleted_at": datetime.now(),
            "deletion_reason": "用户删除"
        }
        del users_db[user_id]

        return {
            "message": "用户已软删除",
            "user_id": user_id,
            "deleted_at": soft_deleted_users[user_id]["deleted_at"],
            "can_restore": True
        }
    else:
        # 硬删除
        deleted_user = users_db.pop(user_id)

        return {
            "message": "用户已永久删除",
            "deleted_user": deleted_user,
            "deleted_at": datetime.now(),
            "can_restore": False
        }

@app.delete("/users/{user_id}/check")
async def check_user_deletion(user_id: int):
    """
    检查用户是否可以安全删除
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    user = users_db[user_id]
    reasons = []
    warnings = []

    # 检查业务规则
    if user["username"] == "admin":
        reasons.append("不能删除管理员账户")

    if user["status"] == UserStatus.SUSPENDED:
        warnings.append("用户账户已被暂停")

    # 这里可以添加更多业务检查，比如：
    # - 检查用户是否有未完成的订单
    # - 检查用户是否有未支付的账单
    # - 检查用户是否有关联的数据

    can_delete = len(reasons) == 0

    return {
        "can_delete": can_delete,
        "reasons": reasons,
        "warnings": warnings,
        "user_id": user_id,
        "username": user["username"]
    }

@app.delete("/products/{product_id}")
async def delete_product(
    product_id: int,
    confirm: bool = Query(False, description="确认删除操作")
):
    """
    删除产品
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="删除操作需要确认，请添加 confirm=true 参数"
        )

    if product_id not in products_db:
        raise HTTPException(
            status_code=404,
            detail="产品未找到"
        )

    product = products_db[product_id]

    # 检查是否可以删除
    if product.inventory > 0:
        raise HTTPException(
            status_code=400,
            detail=f"产品还有库存 ({product.inventory} 件)，无法删除"
        )

    deleted_product = products_db.pop(product_id)

    return {
        "message": "产品删除成功",
        "deleted_product": deleted_product.dict(),
        "deleted_at": datetime.now()
    }

# ============ PATCH 方法示例 ============

@app.patch("/users/{user_id}")
async def partial_update_user(user_id: int, user_data: UserPartialUpdate):
    """
    部分更新用户信息 - PATCH 方法示例
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    user = users_db[user_id]
    update_data = user_data.dict(exclude_unset=True)

    if not update_data:
        return {
            "message": "没有提供更新数据",
            "user": user
        }

    # 检查用户名唯一性
    if "username" in update_data:
        for uid, existing_user in users_db.items():
            if uid != user_id and existing_user["username"] == update_data["username"]:
                raise HTTPException(
                    status_code=409,
                    detail="用户名已被使用"
                )

    # 只更新提供的字段
    for field, value in update_data.items():
        user[field] = value

    user["updated_at"] = datetime.now()

    return {
        "message": "用户信息部分更新成功",
        "updated_fields": list(update_data.keys()),
        "user": user
    }

class JsonPatchOperation(BaseModel):
    op: str = Field(..., regex=r"^(add|remove|replace|move|copy|test)$")
    path: str = Field(..., regex=r"^(/[^/]+)*$")
    value: Optional[Any] = None
    from_path: Optional[str] = Field(None, regex=r"^(/[^/]+)*$")

@app.patch("/users/{user_id}/json-patch")
async def json_patch_user(user_id: int, operations: List[JsonPatchOperation]):
    """
    使用 JSON Patch 标准更新用户
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    try:
        user = users_db[user_id].copy()
        applied_operations = []

        def get_path_parts(path: str) -> List[str]:
            if path == "":
                return []
            return [part.replace("~1", "/").replace("~0", "~")
                   for part in path[1:].split("/")]

        def get_value_at_path(obj: dict, path_parts: List[str]):
            current = obj
            for part in path_parts:
                if part in current:
                    current = current[part]
                else:
                    return None
            return current

        def set_value_at_path(obj: dict, path_parts: List[str], value: Any):
            current = obj
            for part in path_parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            current[path_parts[-1]] = value

        def delete_value_at_path(obj: dict, path_parts: List[str]):
            if not path_parts:
                return
            current = obj
            for part in path_parts[:-1]:
                if part in current:
                    current = current[part]
                else:
                    return
            if path_parts[-1] in current:
                del current[path_parts[-1]]

        for op in operations:
            path_parts = get_path_parts(op.path)

            if op.op == "add":
                if op.value is None:
                    raise ValueError("ADD 操作需要 value 字段")
                set_value_at_path(user, path_parts, op.value)

            elif op.op == "remove":
                delete_value_at_path(user, path_parts)

            elif op.op == "replace":
                if op.value is None:
                    raise ValueError("REPLACE 操作需要 value 字段")
                if get_value_at_path(user, path_parts) is None:
                    raise ValueError(f"路径 {op.path} 不存在")
                set_value_at_path(user, path_parts, op.value)

            elif op.op == "move":
                if op.from_path is None:
                    raise ValueError("MOVE 操作需要 from_path 字段")
                from_parts = get_path_parts(op.from_path)
                value = get_value_at_path(user, from_parts)
                if value is None:
                    raise ValueError(f"源路径 {op.from_path} 不存在")
                delete_value_at_path(user, from_parts)
                set_value_at_path(user, path_parts, value)

            elif op.op == "copy":
                if op.from_path is None:
                    raise ValueError("COPY 操作需要 from_path 字段")
                from_parts = get_path_parts(op.from_path)
                value = get_value_at_path(user, from_parts)
                if value is None:
                    raise ValueError(f"源路径 {op.from_path} 不存在")
                set_value_at_path(user, path_parts, value)

            elif op.op == "test":
                if op.value is None:
                    raise ValueError("TEST 操作需要 value 字段")
                current_value = get_value_at_path(user, path_parts)
                if current_value != op.value:
                    raise ValueError(f"TEST 失败: 路径 {op.path} 的值不匹配")

            applied_operations.append(op.dict())

        # 更新数据库
        user["updated_at"] = datetime.now()
        users_db[user_id] = user

        return {
            "message": "JSON Patch 更新成功",
            "applied_operations": len(applied_operations),
            "user": user
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"JSON Patch 错误: {str(e)}"
        )

@app.patch("/products/{product_id}/inventory")
async def update_product_inventory(
    product_id: int,
    operation: str = Query(..., regex=r"^(set|add|subtract)$"),
    quantity: int = Query(..., gt=0),
    reason: Optional[str] = None
):
    """
    更新产品库存
    """
    if product_id not in products_db:
        raise HTTPException(
            status_code=404,
            detail="产品未找到"
        )

    product = products_db[product_id]
    old_inventory = product.inventory

    if operation == "set":
        product.inventory = quantity
    elif operation == "add":
        product.inventory += quantity
    elif operation == "subtract":
        if product.inventory < quantity:
            raise HTTPException(
                status_code=400,
                detail="库存不足"
            )
        product.inventory -= quantity

    product.updated_at = datetime.now()

    return {
        "message": "库存更新成功",
        "product_id": product_id,
        "inventory_change": {
            "old": old_inventory,
            "new": product.inventory,
            "change": product.inventory - old_inventory,
            "operation": operation,
            "quantity": quantity
        },
        "reason": reason,
        "updated_at": product.updated_at
    }

# ============ 高级功能示例 ============

@app.patch("/users/{user_id}/conditional")
async def conditional_update_user(
    user_id: int,
    updates: Dict[str, Any],
    if_match: Optional[str] = Header(None)
):
    """
    条件更新 - 使用 ETag 进行乐观锁控制
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    user = users_db[user_id]

    # 生成 ETag
    user_json = json.dumps(user, sort_keys=True, default=str)
    current_etag = f'"{hashlib.md5(user_json.encode()).hexdigest()}"'

    # 检查 ETag
    if if_match and if_match != current_etag:
        raise HTTPException(
            status_code=412,
            detail="资源已被修改，请重新获取最新版本"
        )

    # 执行更新
    updated_fields = []
    for field, value in updates.items():
        if field in user:
            old_value = user[field]
            user[field] = value
            updated_fields.append({
                "field": field,
                "old_value": old_value,
                "new_value": value
            })

    if updated_fields:
        user["updated_at"] = datetime.now()

    # 生成新的 ETag
    new_user_json = json.dumps(user, sort_keys=True, default=str)
    new_etag = f'"{hashlib.md5(new_user_json.encode()).hexdigest()}"'

    from fastapi import Response
    return {
        "message": "条件更新成功",
        "updated_fields": updated_fields,
        "user": user
    }, {
        "ETag": new_etag
    }

@app.post("/users/{user_id}/restore")
async def restore_user(user_id: int):
    """
    恢复软删除的用户
    """
    if user_id not in soft_deleted_users:
        raise HTTPException(
            status_code=404,
            detail="未找到已删除的用户"
        )

    if user_id in users_db:
        raise HTTPException(
            status_code=400,
            detail="用户已存在，无法恢复"
        )

    # 恢复用户
    user = soft_deleted_users.pop(user_id)
    user.pop("deleted_at", None)
    user.pop("deletion_reason", None)
    user["updated_at"] = datetime.now()
    users_db[user_id] = user

    return {
        "message": "用户恢复成功",
        "user": user,
        "restored_at": datetime.now()
    }

# ============ 批量操作示例 ============

class BatchOperation(BaseModel):
    resource_id: int
    operation: str
    data: Optional[Dict[str, Any]] = None

@app.patch("/users/batch")
async def batch_update_users(operations: List[BatchOperation]):
    """
    批量更新用户
    """
    if len(operations) > 10:
        raise HTTPException(
            status_code=400,
            detail="一次最多批量更新10个用户"
        )

    results = []
    errors = []

    for batch_op in operations:
        try:
            if batch_op.resource_id not in users_db:
                errors.append({
                    "resource_id": batch_op.resource_id,
                    "error": "用户未找到"
                })
                continue

            user = users_db[batch_op.resource_id]
            updated_fields = []

            if batch_op.operation == "deactivate":
                user["is_active"] = False
                user["status"] = UserStatus.INACTIVE
                updated_fields.append("status")

            elif batch_op.operation == "activate":
                user["is_active"] = True
                user["status"] = UserStatus.ACTIVE
                updated_fields.append("status")

            elif batch_op.operation == "update" and batch_op.data:
                for field, value in batch_op.data.items():
                    if field in user:
                        user[field] = value
                        updated_fields.append(field)

            if updated_fields:
                user["updated_at"] = datetime.now()

            results.append({
                "resource_id": batch_op.resource_id,
                "operation": batch_op.operation,
                "updated_fields": updated_fields,
                "success": True
            })

        except Exception as e:
            errors.append({
                "resource_id": batch_op.resource_id,
                "operation": batch_op.operation,
                "error": str(e)
            })

    return {
        "message": "批量更新完成",
        "summary": {
            "total": len(operations),
            "success": len(results),
            "failed": len(errors)
        },
        "results": results,
        "errors": errors
    }

# ============ 启动信息 ============

@app.get("/")
async def root():
    """API 根路径"""
    return {
        "message": "HTTP 方法示例 API",
        "available_methods": {
            "put": [
                "/users/{id} - 完整更新用户",
                "/users/{id}/create-or-update - 创建或更新用户",
                "/products/{id} - 更新产品"
            ],
            "delete": [
                "/users/{id} - 删除用户（支持软删除）",
                "/users/{id}/check - 检查删除安全性",
                "/products/{id} - 删除产品"
            ],
            "patch": [
                "/users/{id} - 部分更新用户",
                "/users/{id}/json-patch - JSON Patch 更新",
                "/products/{id}/inventory - 更新库存",
                "/users/{id}/conditional - 条件更新"
            ]
        },
        "features": [
            "完整的 CRUD 操作",
            "软删除和恢复",
            "JSON Patch 支持",
            "条件更新和乐观锁",
            "批量操作"
        ]
    }

@app.get("/users")
async def get_users(include_deleted: bool = Query(False)):
    """获取用户列表"""
    all_users = list(users_db.values())

    if include_deleted:
        all_users.extend(soft_deleted_users.values())

    return {
        "users": all_users,
        "total_active": len(users_db),
        "total_deleted": len(soft_deleted_users)
    }

@app.get("/products")
async def get_products():
    """获取产品列表"""
    return {
        "products": [product.dict() for product in products_db.values()],
        "total": len(products_db)
    }

@app.on_event("startup")
async def startup_event():
    """应用启动时的初始化"""
    print("🚀 HTTP 方法示例 API 启动成功！")
    print(f"👥 初始用户: {len(users_db)} 个")
    print(f"📦 初始产品: {len(products_db)} 个")
    print("📖 访问 http://127.0.0.1:8000/docs 查看交互式文档")
    print("\n🔧 可用功能:")
    print("- PUT 方法: 完整更新资源")
    print("- DELETE 方法: 删除资源（支持软删除）")
    print("- PATCH 方法: 部分更新资源")
    print("- JSON Patch: 标准化的更新操作")
    print("- 条件更新: 乐观锁控制")
    print("- 批量操作: 高效的批量更新")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

"""
启动命令：
uvicorn http_methods_examples:app --reload

测试端点：
# PUT 方法
PUT /users/1 - 完整更新用户
PUT /users/999/create-or-update - 创建或更新用户
PUT /products/1 - 更新产品

# DELETE 方法
DELETE /users/1 - 删除用户（默认软删除）
DELETE /users/1?force=false&soft=false - 硬删除用户
DELETE /users/1/check - 检查删除安全性
DELETE /products/1?confirm=true - 删除产品

# PATCH 方法
PATCH /users/1 - 部分更新用户
PATCH /users/1/json-patch - JSON Patch 更新
PATCH /products/1/inventory - 更新库存
PATCH /users/1/conditional - 条件更新

# 批量操作
PATCH /users/batch - 批量更新用户

# 其他功能
POST /users/1/restore - 恢复软删除的用户
GET /users - 获取用户列表
GET /products - 获取产品列表

这个示例展示了：
1. PUT 方法 - 完整资源更新和创建
2. DELETE 方法 - 软删除、硬删除、安全性检查
3. PATCH 方法 - 部分更新、JSON Patch、条件更新
4. 高级功能 - 乐观锁、批量操作、恢复功能
5. 实际业务场景的应用
6. 完整的错误处理和验证
7. 幂等性保证
8. RESTful 最佳实践
"""