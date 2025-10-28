# PATCH 方法详解

## 📋 学习目标
- 理解 PATCH 方法的概念和用途
- 掌握在 FastAPI 中实现部分更新功能
- 学会处理 JSON Patch 操作
- 了解 PATCH 与 PUT 的区别

## 🎯 前置知识
- 已完成 [DELETE 方法详解](02_DELETE方法.md)
- 了解 JSON 数据结构和操作

## 🤔 什么是 PATCH 方法？

PATCH 方法用于**部分更新**资源，主要特点：

- **部分性**：只更新需要修改的字段
- **灵活性**：支持多种更新格式
- **幂等性**：多次执行结果相同
- **效率性**：减少数据传输量

**HTTP 方法对比：**
| 方法 | 用途 | 数据完整性 | 幂等性 | 效率 |
|------|------|------------|--------|------|
| GET | 获取资源 | - | 是 | 高 |
| POST | 创建资源 | 部分 | 否 | 中 |
| PUT | 完整更新 | 完整 | 是 | 低 |
| PATCH | 部分更新 | 部分 | 是 | 高 |
| DELETE | 删除资源 | - | 是 | 高 |

**PATCH 常见格式：**
- **JSON Patch**：标准化的操作格式
- **JSON Merge Patch**：简单的合并格式
- **自定义格式**：应用特定的更新格式

## 🚀 基本 PATCH 方法使用

### 简单部分更新

```python
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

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
        "bio": "这是我的个人简介",
        "is_active": True,
        "updated_at": "2024-01-01T00:00:00Z"
    },
    2: {
        "id": 2,
        "username": "lisi",
        "email": "lisi@example.com",
        "full_name": "李四",
        "age": 30,
        "city": "上海",
        "bio": "软件工程师",
        "is_active": True,
        "updated_at": "2024-01-02T00:00:00Z"
    }
}

class UserPartialUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=20)
    email: Optional[str] = None
    full_name: Optional[str] = Field(None, max_length=50)
    age: Optional[int] = Field(None, ge=13, le=120)
    city: Optional[str] = None
    bio: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None

@app.patch("/users/{user_id}")
async def partial_update_user(user_id: int, user_data: UserPartialUpdate):
    """
    部分更新用户信息
    """
    # 检查用户是否存在
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    user = users_db[user_id]

    # 只更新提供的字段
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

    # 执行部分更新
    for field, value in update_data.items():
        user[field] = value

    # 更新时间戳
    user["updated_at"] = datetime.now().isoformat()

    return {
        "message": "用户信息部分更新成功",
        "updated_fields": list(update_data.keys()),
        "user": user
    }
```

### 灵活的字段更新

```python
@app.patch("/users/{user_id}/flexible")
async def flexible_update_user(user_id: int, updates: Dict[str, Any]):
    """
    灵活的用户更新 - 接受任意字段
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    user = users_db[user_id]

    # 定义允许更新的字段
    allowed_fields = {
        "username": str,
        "email": str,
        "full_name": str,
        "age": int,
        "city": str,
        "bio": str,
        "is_active": bool
    }

    updated_fields = []
    errors = []

    for field, value in updates.items():
        if field not in allowed_fields:
            errors.append(f"不允许更新字段: {field}")
            continue

        # 类型检查
        expected_type = allowed_fields[field]
        if not isinstance(value, expected_type):
            errors.append(f"字段 {field} 类型错误，期望 {expected_type.__name__}")
            continue

        # 业务规则检查
        if field == "username":
            for uid, existing_user in users_db.items():
                if uid != user_id and existing_user["username"] == value:
                    errors.append(f"用户名 {value} 已被使用")
                    break

        if field == "age" and (value < 13 or value > 120):
            errors.append(f"年龄 {value} 不在有效范围内")

        if not errors or field not in [e.split(" ")[-1] for e in errors]:
            user[field] = value
            updated_fields.append(field)

    if errors:
        raise HTTPException(
            status_code=400,
            detail={"message": "更新失败", "errors": errors}
        )

    if updated_fields:
        user["updated_at"] = datetime.now().isoformat()

    return {
        "message": "灵活更新完成",
        "updated_fields": updated_fields,
        "errors": errors,
        "user": user
    }
```

## 🎨 JSON Patch 操作

### JSON Patch 标准实现

```python
from enum import Enum
from typing import List, Union

class PatchOperation(str, Enum):
    ADD = "add"
    REMOVE = "remove"
    REPLACE = "replace"
    MOVE = "move"
    COPY = "copy"
    TEST = "test"

class JsonPatch(BaseModel):
    op: PatchOperation
    path: str = Field(..., regex=r"^(/[^/]+)*$")
    value: Optional[Any] = None
    from_path: Optional[str] = Field(None, regex=r"^(/[^/]+)*$")

    @validator('from_path')
    def from_path_required_for_move_copy(cls, v, values):
        op = values.get('op')
        if op in [PatchOperation.MOVE, PatchOperation.COPY] and v is None:
            raise ValueError(f"操作 {op} 需要 from_path 字段")
        return v

def apply_json_patch(document: dict, patches: List[JsonPatch]) -> dict:
    """
    应用 JSON Patch 操作到文档
    """
    result = document.copy()

    def get_pointer_path(path: str) -> list:
        """将 JSON Pointer 路径转换为列表"""
        if path == "":
            return []
        return [part.replace("~1", "/").replace("~0", "~")
                for part in path[1:].split("/")]

    def get_value_at_path(obj: dict, path: list):
        """获取指定路径的值"""
        current = obj
        for key in path[:-1]:
            if isinstance(current, dict) and key in current:
                current = current[key]
            elif isinstance(current, list) and key.isdigit():
                index = int(key)
                if 0 <= index < len(current):
                    current = current[index]
                else:
                    return None
            else:
                return None
        return current

    def set_value_at_path(obj: dict, path: list, value: Any):
        """设置指定路径的值"""
        current = obj
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[path[-1]] = value

    def delete_value_at_path(obj: dict, path: list):
        """删除指定路径的值"""
        if not path:
            return

        current = obj
        for key in path[:-1]:
            if key in current:
                current = current[key]
            else:
                return

        if path[-1] in current:
            del current[path[-1]]

    for patch in patches:
        path_parts = get_pointer_path(patch.path)

        if patch.op == PatchOperation.ADD:
            if patch.value is None:
                raise ValueError("ADD 操作需要 value 字段")
            set_value_at_path(result, path_parts, patch.value)

        elif patch.op == PatchOperation.REMOVE:
            delete_value_at_path(result, path_parts)

        elif patch.op == PatchOperation.REPLACE:
            if patch.value is None:
                raise ValueError("REPLACE 操作需要 value 字段")
            # 检查路径是否存在
            if get_value_at_path(result, path_parts) is None:
                raise ValueError(f"路径 {patch.path} 不存在")
            set_value_at_path(result, path_parts, patch.value)

        elif patch.op == PatchOperation.MOVE:
            if patch.from_path is None:
                raise ValueError("MOVE 操作需要 from_path 字段")
            from_parts = get_pointer_path(patch.from_path)
            value = get_value_at_path(result, from_parts)
            if value is None:
                raise ValueError(f"源路径 {patch.from_path} 不存在")
            delete_value_at_path(result, from_parts)
            set_value_at_path(result, path_parts, value)

        elif patch.op == PatchOperation.COPY:
            if patch.from_path is None:
                raise ValueError("COPY 操作需要 from_path 字段")
            from_parts = get_pointer_path(patch.from_path)
            value = get_value_at_path(result, from_parts)
            if value is None:
                raise ValueError(f"源路径 {patch.from_path} 不存在")
            set_value_at_path(result, path_parts, value)

        elif patch.op == PatchOperation.TEST:
            if patch.value is None:
                raise ValueError("TEST 操作需要 value 字段")
            current_value = get_value_at_path(result, path_parts)
            if current_value != patch.value:
                raise ValueError(f"TEST 失败: 路径 {patch.path} 的值不匹配")

    return result

@app.patch("/users/{user_id}/json-patch")
async def json_patch_user(user_id: int, patches: List[JsonPatch]):
    """
    使用 JSON Patch 标准更新用户
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    try:
        updated_user = apply_json_patch(users_db[user_id], patches)
        users_db[user_id] = updated_user
        updated_user["updated_at"] = datetime.now().isoformat()

        return {
            "message": "JSON Patch 更新成功",
            "patches_applied": len(patches),
            "user": updated_user
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"JSON Patch 错误: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"更新失败: {str(e)}"
        )
```

### JSON Merge Patch

```python
def apply_merge_patch(document: dict, patch: dict) -> dict:
    """
    应用 JSON Merge Patch
    """
    result = document.copy()

    def merge(target: dict, source: dict):
        for key, value in source.items():
            if value is None:
                # null 表示删除该字段
                target.pop(key, None)
            elif isinstance(value, dict) and isinstance(target.get(key), dict):
                # 递归合并对象
                merge(target[key], value)
            else:
                # 直接替换
                target[key] = value

    merge(result, patch)
    return result

@app.patch("/users/{user_id}/merge-patch")
async def merge_patch_user(user_id: int, patch: Dict[str, Any]):
    """
    使用 JSON Merge Patch 更新用户
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    try:
        updated_user = apply_merge_patch(users_db[user_id], patch)
        updated_user["updated_at"] = datetime.now().isoformat()
        users_db[user_id] = updated_user

        return {
            "message": "JSON Merge Patch 更新成功",
            "patch_fields": list(patch.keys()),
            "user": updated_user
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"更新失败: {str(e)}"
        )
```

## 🎯 实际应用示例

### 产品库存更新

```python
from typing import Union
from decimal import Decimal

# 模拟产品数据库
products_db = {
    1: {
        "id": 1,
        "name": "笔记本电脑",
        "price": 5999.99,
        "inventory": 50,
        "category": "电子产品",
        "tags": ["电脑", "笔记本"],
        "status": "active",
        "metadata": {
            "brand": "联想",
            "model": "ThinkPad T14"
        }
    }
}

class InventoryUpdate(BaseModel):
    operation: str = Field(..., regex=r"^(set|add|subtract)$")
    quantity: int = Field(..., gt=0)

class PriceUpdate(BaseModel):
    new_price: Decimal = Field(..., gt=0)
    reason: Optional[str] = None

class ProductMetadataUpdate(BaseModel):
    brand: Optional[str] = None
    model: Optional[str] = None
    specifications: Optional[Dict[str, Any]] = None

@app.patch("/products/{product_id}/inventory")
async def update_product_inventory(
    product_id: int,
    update: InventoryUpdate,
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
    old_inventory = product["inventory"]

    if update.operation == "set":
        product["inventory"] = update.quantity
    elif update.operation == "add":
        product["inventory"] += update.quantity
    elif update.operation == "subtract":
        if product["inventory"] < update.quantity:
            raise HTTPException(
                status_code=400,
                detail="库存不足"
            )
        product["inventory"] -= update.quantity

    # 记录库存变更日志
    change_log = {
        "product_id": product_id,
        "old_inventory": old_inventory,
        "new_inventory": product["inventory"],
        "operation": update.operation,
        "quantity": update.quantity,
        "reason": reason,
        "timestamp": datetime.now()
    }

    return {
        "message": "库存更新成功",
        "product_id": product_id,
        "inventory_change": {
            "old": old_inventory,
            "new": product["inventory"],
            "change": product["inventory"] - old_inventory
        },
        "change_log": change_log
    }

@app.patch("/products/{product_id}/price")
async def update_product_price(product_id: int, price_update: PriceUpdate):
    """
    更新产品价格
    """
    if product_id not in products_db:
        raise HTTPException(
            status_code=404,
            detail="产品未找到"
        )

    product = products_db[product_id]
    old_price = product["price"]

    # 验证价格变更
    if abs(float(price_update.new_price) - old_price) / old_price > 0.5:
        raise HTTPException(
            status_code=400,
            detail="价格变动不能超过50%"
        )

    product["price"] = float(price_update.new_price)

    return {
        "message": "价格更新成功",
        "product_id": product_id,
        "price_change": {
            "old": old_price,
            "new": float(price_update.new_price),
            "change_percent": ((float(price_update.new_price) - old_price) / old_price) * 100
        },
        "reason": price_update.reason
    }
```

### 用户偏好设置更新

```python
# 模拟用户偏好设置
user_preferences_db = {
    1: {
        "theme": "light",
        "language": "zh-CN",
        "notifications": {
            "email": True,
            "push": False,
            "sms": False
        },
        "privacy": {
            "profile_visibility": "public",
            "show_email": False,
            "show_phone": False
        },
        "ui": {
            "sidebar_collapsed": False,
            "items_per_page": 20,
            "auto_save": True
        }
    }
}

@app.patch("/users/{user_id}/preferences")
async def update_user_preferences(
    user_id: int,
    preferences: Dict[str, Any],
    section: Optional[str] = None
):
    """
    更新用户偏好设置
    """
    if user_id not in user_preferences_db:
        raise HTTPException(
            status_code=404,
            detail="用户偏好设置未找到"
        )

    current_prefs = user_preferences_db[user_id]

    # 验证偏好设置
    valid_sections = ["theme", "language", "notifications", "privacy", "ui"]
    valid_themes = ["light", "dark", "auto"]
    valid_languages = ["zh-CN", "en-US", "ja-JP"]

    updated_fields = []
    errors = []

    for key, value in preferences.items():
        if section:
            # 更新特定部分
            if section not in current_prefs:
                errors.append(f"偏好部分 '{section}' 不存在")
                continue

            if key not in current_prefs[section]:
                errors.append(f"偏好项 '{section}.{key}' 不存在")
                continue

            # 验证具体值
            if section == "notifications" and key in current_prefs[section]:
                if not isinstance(value, bool):
                    errors.append(f"通知设置 '{key}' 必须是布尔值")
                    continue

            elif section == "ui" and key == "items_per_page":
                if not isinstance(value, int) or not (10 <= value <= 100):
                    errors.append(f"每页显示数量必须在10-100之间")
                    continue

            current_prefs[section][key] = value
            updated_fields.append(f"{section}.{key}")

        else:
            # 直接更新顶级字段
            if key not in valid_sections:
                errors.append(f"偏好部分 '{key}' 不存在")
                continue

            if key == "theme" and value not in valid_themes:
                errors.append(f"主题必须是: {', '.join(valid_themes)}")
                continue

            if key == "language" and value not in valid_languages:
                errors.append(f"语言必须是: {', '.join(valid_languages)}")
                continue

            if isinstance(value, dict):
                # 合并字典
                current_prefs[key].update(value)
                updated_fields.append(f"{key} (merged)")
            else:
                current_prefs[key] = value
                updated_fields.append(key)

    if errors:
        raise HTTPException(
            status_code=400,
            detail={"message": "偏好更新失败", "errors": errors}
        )

    return {
        "message": "用户偏好更新成功",
        "updated_fields": updated_fields,
        "errors": errors,
        "preferences": current_prefs
    }
```

## 🔧 PATCH 最佳实践

### 批量操作支持

```python
class BatchPatchOperation(BaseModel):
    resource_id: int
    operation: str
    data: Dict[str, Any]

@app.patch("/users/batch")
async def batch_update_users(operations: List[BatchPatchOperation]):
    """
    批量更新多个用户
    """
    if len(operations) > 50:
        raise HTTPException(
            status_code=400,
            detail="一次最多批量更新50个用户"
        )

    results = []
    errors = []

    for op in operations:
        try:
            if op.resource_id not in users_db:
                errors.append({
                    "resource_id": op.resource_id,
                    "error": "用户未找到"
                })
                continue

            user = users_db[op.resource_id]
            updated_fields = []

            for field, value in op.data.items():
                if field in user:
                    old_value = user[field]
                    user[field] = value
                    updated_fields.append({
                        "field": field,
                        "old_value": old_value,
                        "new_value": value
                    })

            user["updated_at"] = datetime.now().isoformat()

            results.append({
                "resource_id": op.resource_id,
                "updated_fields": updated_fields,
                "success": True
            })

        except Exception as e:
            errors.append({
                "resource_id": op.resource_id,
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
```

### 条件更新

```python
from fastapi import Header

@app.patch("/users/{user_id}/conditional")
async def conditional_update_user(
    user_id: int,
    updates: Dict[str, Any],
    if_match: Optional[str] = Header(None)
):
    """
    条件更新 - 只有在资源未被修改时才执行更新
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    user = users_db[user_id]

    # 生成 ETag
    import hashlib
    user_json = str(user).encode()
    current_etag = f'"{hashlib.md5(user_json).hexdigest()}"'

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
            user[field] = value
            updated_fields.append(field)

    if updated_fields:
        user["updated_at"] = datetime.now().isoformat()

    return {
        "message": "条件更新成功",
        "updated_fields": updated_fields,
        "user": user,
        "etag": current_etag
    }
```

## 🧪 测试 PATCH 方法

### 使用 curl 测试

```bash
# 简单部分更新
curl -X PATCH "http://127.0.0.1:8000/users/1" \
     -H "Content-Type: application/json" \
     -d '{
       "age": 26,
       "city": "上海"
     }'

# JSON Patch 操作
curl -X PATCH "http://127.0.0.1:8000/users/1/json-patch" \
     -H "Content-Type: application/json" \
     -d '[
       {
         "op": "replace",
         "path": "/age",
         "value": 27
       },
       {
         "op": "add",
         "path": "/bio",
         "value": "更新的个人简介"
       }
     ]'

# JSON Merge Patch
curl -X PATCH "http://127.0.0.1:8000/users/1/merge-patch" \
     -H "Content-Type: application/json" \
     -d '{
       "age": 28,
       "city": null,
       "bio": "使用 merge patch 更新的简介"
     }'

# 库存更新
curl -X PATCH "http://127.0.0.1:8000/products/1/inventory" \
     -H "Content-Type: application/json" \
     -d '{
       "operation": "subtract",
       "quantity": 5
     }'
```

### 使用 Python requests 测试

```python
import requests
import json

# 简单部分更新
update_data = {
    "age": 26,
    "city": "深圳",
    "bio": "新的个人简介"
}

response = requests.patch(
    "http://127.0.0.1:8000/users/1",
    json=update_data
)

print(f"状态码: {response.status_code}")
print(f"响应: {response.json()}")

# JSON Patch 操作
patch_operations = [
    {"op": "replace", "path": "/age", "value": 27},
    {"op": "add", "path": "/nickname", "value": "小明"},
    {"op": "remove", "path": "/bio"}
]

response = requests.patch(
    "http://127.0.0.1:8000/users/1/json-patch",
    json=patch_operations
)

print(f"JSON Patch 结果: {response.json()}")
```

## ✅ 练习

### 练习 1：实现文章部分更新系统
```python
# 实现以下功能：
# PATCH /articles/{id} - 部分更新文章
# PATCH /articles/{id}/metadata - 更新文章元数据
# PATCH /articles/{id}/tags - 更新文章标签
# PATCH /articles/{id}/status - 更新文章状态
```

### 练习 2：实现订单状态更新系统
```python
# 实现以下功能：
# PATCH /orders/{id}/status - 更新订单状态
# PATCH /orders/{id}/items - 更新订单项目
# PATCH /orders/{id}/shipping - 更新配送信息
# PATCH /orders/{id}/payment - 更新支付信息
```

### 练习 3：实现配置部分更新系统
```python
# 实现以下功能：
# PATCH /config/{service} - 部分更新服务配置
# PATCH /features/{feature} - 更新功能开关
# PATCH /permissions/{role} - 更新角色权限
# PATCH /notifications/{user} - 更新通知设置
```

## 🔍 常见问题

### Q: PATCH 和 PUT 的主要区别？
A: PATCH 部分更新，只需要发送修改的字段；PUT 完整更新，需要发送完整的资源数据。

### Q: JSON Patch 和 JSON Merge Patch 的区别？
A: JSON Patch 是标准化的操作列表，支持复杂的操作；JSON Merge Patch 是简单的合并操作。

### Q: 如何处理 PATCH 操作的冲突？
A: 使用 ETag 或版本号进行乐观锁控制，或者使用条件更新。

### Q: PATCH 方法必须是幂等的吗？
A: 是的，PATCH 方法应该是幂等的，相同操作应该产生相同结果。

### Q: 如何验证 PATCH 操作的数据？
A: 在应用补丁之前验证数据的完整性和业务规则。

## 🎉 总结

通过本节学习，你已经掌握：
- ✅ 理解 PATCH 方法的概念和用途
- ✅ 实现基本的资源部分更新
- ✅ JSON Patch 和 JSON Merge Patch 的使用
- ✅ 复杂的部分更新场景
- ✅ 批量和条件更新操作
- ✅ 实际业务场景的应用
- ✅ PATCH 方法的最佳实践

## 🎯 其他 HTTP 方法学习完成！

恭喜你！现在你已经完成了其他 HTTP 方法的学习：
- ✅ PUT 方法 - 完整更新资源
- ✅ DELETE 方法 - 删除资源
- ✅ PATCH 方法 - 部分更新资源

你已经掌握了 RESTful API 的所有核心 HTTP 方法，可以构建完整的 CRUD 操作了！

---

**💡 小贴士**：PATCH 方法非常适合移动端和前端应用，因为它只传输需要修改的数据，大大提高了效率。记住要根据实际需求选择合适的更新策略：PUT 用于完整更新，PATCH 用于部分更新！