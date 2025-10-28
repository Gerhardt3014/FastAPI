# DELETE 方法详解

## 📋 学习目标
- 理解 DELETE 方法的概念和用途
- 掌握在 FastAPI 中实现删除功能
- 学会处理软删除和硬删除
- 了解安全删除和级联删除

## 🎯 前置知识
- 已完成 [PUT 方法详解](01_PUT方法.md)
- 了解数据库操作的基础知识

## 🤔 什么是 DELETE 方法？

DELETE 方法用于删除资源，主要特点：

- **幂等性**：多次删除结果相同
- **危险性**：操作不可逆
- **确认性**：通常需要确认操作
- **级联性**：可能影响相关资源

**删除操作的类型：**
- **硬删除**：永久从数据库中移除
- **软删除**：标记为已删除，但保留数据
- **归档删除**：移到归档表
- **逻辑删除**：设置删除标记

**使用场景：**
- 删除用户账户
- 移除过时数据
- 清理临时文件
- 取消订单

## 🚀 基本 DELETE 方法使用

### 简单资源删除

```python
from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

app = FastAPI()

# 模拟数据库
users_db = {
    1: {"id": 1, "username": "zhangsan", "email": "zhangsan@example.com"},
    2: {"id": 2, "username": "lisi", "email": "lisi@example.com"},
    3: {"id": 3, "username": "wangwu", "email": "wangwu@example.com"}
}

@app.delete("/users/{user_id}")
async def delete_user(user_id: int, force: bool = Query(False, description="强制删除，跳过确认")):
    """
    删除用户
    """
    # 检查用户是否存在
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    # 检查是否可以删除（业务逻辑）
    user = users_db[user_id]
    if user["username"] == "admin" and not force:
        raise HTTPException(
            status_code=403,
            detail="不能删除管理员账户，如需删除请使用 force=true"
        )

    # 删除用户
    deleted_user = users_db.pop(user_id)

    return {
        "message": "用户删除成功",
        "deleted_user": deleted_user,
        "deleted_at": datetime.now()
    }
```

### 批量删除

```python
@app.delete("/users")
async def delete_multiple_users(
    user_ids: list[int] = Query(..., description="要删除的用户ID列表"),
    confirm: bool = Query(False, description="确认批量删除操作")
):
    """
    批量删除用户
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="批量删除需要确认，请添加 confirm=true 参数"
        )

    if len(user_ids) > 100:
        raise HTTPException(
            status_code=400,
            detail="一次最多删除100个用户"
        )

    deleted_users = []
    failed_deletions = []

    for user_id in user_ids:
        if user_id not in users_db:
            failed_deletions.append({"user_id": user_id, "reason": "用户未找到"})
            continue

        # 检查是否可以删除
        user = users_db[user_id]
        if user["username"] == "admin":
            failed_deletions.append({"user_id": user_id, "reason": "不能删除管理员"})
            continue

        # 执行删除
        deleted_user = users_db.pop(user_id)
        deleted_users.append(deleted_user)

    return {
        "message": "批量删除操作完成",
        "summary": {
            "requested": len(user_ids),
            "deleted": len(deleted_users),
            "failed": len(failed_deletions)
        },
        "deleted_users": deleted_users,
        "failed_deletions": failed_deletions
    }
```

## 🎨 软删除实现

### 软删除模型

```python
from typing import Dict, Any
from enum import Enum

class DeletionStatus(str, Enum):
    ACTIVE = "active"
    DELETED = "deleted"
    ARCHIVED = "archived"

# 模拟支持软删除的数据库
products_db = {
    1: {
        "id": 1,
        "name": "笔记本电脑",
        "price": 5999.99,
        "status": DeletionStatus.ACTIVE,
        "created_at": "2024-01-01T00:00:00Z",
        "deleted_at": None,
        "deleted_by": None
    },
    2: {
        "id": 2,
        "name": "无线鼠标",
        "price": 99.99,
        "status": DeletionStatus.ACTIVE,
        "created_at": "2024-01-02T00:00:00Z",
        "deleted_at": None,
        "deleted_by": None
    }
}

class SoftDeleteResponse(BaseModel):
    message: str
    product_id: int
    status: DeletionStatus
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[str] = None
    can_restore: bool = True

@app.delete("/products/{product_id}/soft", response_model=SoftDeleteResponse)
async def soft_delete_product(
    product_id: int,
    deleted_by: str = Query(..., description="删除操作者"),
    reason: Optional[str] = Query(None, description="删除原因")
):
    """
    软删除产品
    """
    if product_id not in products_db:
        raise HTTPException(
            status_code=404,
            detail="产品未找到"
        )

    product = products_db[product_id]

    # 检查是否已经删除
    if product["status"] != DeletionStatus.ACTIVE:
        raise HTTPException(
            status_code=400,
            detail=f"产品已处于 {product['status']} 状态"
        )

    # 执行软删除
    product["status"] = DeletionStatus.DELETED
    product["deleted_at"] = datetime.now()
    product["deleted_by"] = deleted_by
    if reason:
        product["deletion_reason"] = reason

    return SoftDeleteResponse(
        message="产品已软删除",
        product_id=product_id,
        status=product["status"],
        deleted_at=product["deleted_at"],
        deleted_by=deleted_by,
        can_restore=True
    )
```

### 恢复软删除的资源

```python
@app.post("/products/{product_id}/restore")
async def restore_product(
    product_id: int,
    restored_by: str = Query(..., description="恢复操作者"),
    reason: Optional[str] = Query(None, description="恢复原因")
):
    """
    恢复软删除的产品
    """
    if product_id not in products_db:
        raise HTTPException(
            status_code=404,
            detail="产品未找到"
        )

    product = products_db[product_id]

    # 检查是否可以恢复
    if product["status"] != DeletionStatus.DELETED:
        raise HTTPException(
            status_code=400,
            detail=f"产品状态为 {product['status']}，无法恢复"
        )

    # 执行恢复
    product["status"] = DeletionStatus.ACTIVE
    product["restored_at"] = datetime.now()
    product["restored_by"] = restored_by
    if reason:
        product["restoration_reason"] = reason

    # 清理删除相关字段
    product["deleted_at"] = None
    product["deleted_by"] = None

    return {
        "message": "产品恢复成功",
        "product_id": product_id,
        "status": product["status"],
        "restored_at": product["restored_at"],
        "restored_by": restored_by
    }
```

## 🔧 级联删除和安全删除

### 级联删除处理

```python
# 模拟相关数据
orders_db = {
    1001: {"id": 1001, "user_id": 1, "total": 299.99, "status": "completed"},
    1002: {"id": 1002, "user_id": 1, "total": 599.99, "status": "pending"},
    1003: {"id": 1003, "user_id": 2, "total": 199.99, "status": "completed"}
}

reviews_db = {
    1: {"id": 1, "user_id": 1, "product_id": 1, "rating": 5, "comment": "很好"},
    2: {"id": 2, "user_id": 1, "product_id": 2, "rating": 4, "comment": "不错"},
    3: {"id": 3, "user_id": 2, "product_id": 1, "rating": 3, "comment": "一般"}
}

@app.delete("/users/{user_id}/cascade")
async def cascade_delete_user(
    user_id: int,
    delete_orders: bool = Query(True, description="是否同时删除用户订单"),
    delete_reviews: bool = Query(True, description="是否同时删除用户评价"),
    backup_data: bool = Query(True, description="是否备份数据")
):
    """
    级联删除用户及其相关数据
    """
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail="用户未找到"
        )

    # 收集将被删除的数据
    deleted_data = {
        "user": None,
        "orders": [],
        "reviews": []
    }

    # 备份数据（如果需要）
    backup_info = None
    if backup_data:
        backup_info = {
            "user": users_db[user_id],
            "orders": [order for order in orders_db.values() if order["user_id"] == user_id],
            "reviews": [review for review in reviews_db.values() if review["user_id"] == user_id],
            "backup_time": datetime.now()
        }

    # 删除用户订单
    if delete_orders:
        orders_to_delete = [order_id for order_id, order in orders_db.items()
                          if order["user_id"] == user_id]
        for order_id in orders_to_delete:
            deleted_data["orders"].append(orders_db.pop(order_id))

    # 删除用户评价
    if delete_reviews:
        reviews_to_delete = [review_id for review_id, review in reviews_db.items()
                           if review["user_id"] == user_id]
        for review_id in reviews_to_delete:
            deleted_data["reviews"].append(reviews_db.pop(review_id))

    # 删除用户
    deleted_data["user"] = users_db.pop(user_id)

    return {
        "message": "用户级联删除成功",
        "user_id": user_id,
        "deleted_items": {
            "user": 1,
            "orders": len(deleted_data["orders"]),
            "reviews": len(deleted_data["reviews"])
        },
        "deleted_data": deleted_data,
        "backup_info": backup_info if backup_data else "未备份数据"
    }
```

### 安全删除检查

```python
from typing import List

class DeletionCheck(BaseModel):
    can_delete: bool
    reasons: List[str]
    warnings: List[str]
    dependent_items: Dict[str, int]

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
    dependent_items = {}

    # 检查用户订单
    user_orders = [order for order in orders_db.values() if order["user_id"] == user_id]
    if user_orders:
        pending_orders = [order for order in user_orders if order["status"] == "pending"]
        if pending_orders:
            reasons.append(f"用户有 {len(pending_orders)} 个待处理订单")
        else:
            warnings.append(f"用户有 {len(user_orders)} 个历史订单")
        dependent_items["orders"] = len(user_orders)

    # 检查用户评价
    user_reviews = [review for review in reviews_db.values() if review["user_id"] == user_id]
    if user_reviews:
        warnings.append(f"用户有 {len(user_reviews)} 个评价，删除后评价也会被删除")
        dependent_items["reviews"] = len(user_reviews)

    # 检查是否为管理员
    if user["username"] == "admin":
        reasons.append("不能删除管理员账户")

    # 检查最近活动
    # 这里可以检查用户最近是否有登录或其他活动

    can_delete = len(reasons) == 0

    return DeletionCheck(
        can_delete=can_delete,
        reasons=reasons,
        warnings=warnings,
        dependent_items=dependent_items
    )
```

## 🎯 实际应用示例

### 文件系统删除

```python
import os
import shutil
from pathlib import Path

# 模拟文件系统
file_system = {
    "/home/user/docs/report.pdf": {"size": 1024000, "created": "2024-01-01"},
    "/home/user/docs/data.xlsx": {"size": 2048000, "created": "2024-01-02"},
    "/home/user/images/photo.jpg": {"size": 3072000, "created": "2024-01-03"}
}

@app.delete("/files{file_path:path}")
async def delete_file(
    file_path: str,
    permanent: bool = Query(False, description="永久删除，不移动到回收站"),
    confirm: bool = Query(False, description="确认删除操作")
):
    """
    删除文件
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="删除操作需要确认，请添加 confirm=true 参数"
        )

    full_path = f"/home/user{file_path}"

    # 安全检查
    if full_path not in file_system:
        raise HTTPException(
            status_code=404,
            detail="文件未找到"
        )

    # 检查路径安全性
    if ".." in file_path or file_path.startswith("/"):
        raise HTTPException(
            status_code=403,
            detail="不安全的路径"
        )

    file_info = file_system[full_path]

    # 模拟删除操作
    if permanent:
        # 永久删除
        del file_system[full_path]
        action = "永久删除"
    else:
        # 移动到回收站（模拟）
        trash_path = f"/home/user/.trash/{os.path.basename(file_path)}"
        file_system[trash_path] = file_info
        del file_system[full_path]
        action = "移动到回收站"

    return {
        "message": f"文件{action}成功",
        "file_path": file_path,
        "file_info": file_info,
        "action": action,
        "deleted_at": datetime.now()
    }
```

### 评论系统删除

```python
# 模拟评论系统
comments_db = {
    1: {
        "id": 1,
        "post_id": 101,
        "user_id": 1,
        "content": "这是一条评论",
        "status": "active",
        "created_at": "2024-01-01T10:00:00Z",
        "replies": [2, 3]
    },
    2: {
        "id": 2,
        "post_id": 101,
        "user_id": 2,
        "content": "这是一条回复",
        "status": "active",
        "created_at": "2024-01-01T10:05:00Z",
        "replies": []
    },
    3: {
        "id": 3,
        "post_id": 101,
        "user_id": 3,
        "content": "这是另一条回复",
        "status": "active",
        "created_at": "2024-01-01T10:10:00Z",
        "replies": []
    }
}

@app.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: int,
    delete_method: str = Query("soft", regex=r"^(soft|hard|hide)$"),
    current_user_id: int = Query(..., description="当前用户ID")
):
    """
    删除评论
    """
    if comment_id not in comments_db:
        raise HTTPException(
            status_code=404,
            detail="评论未找到"
        )

    comment = comments_db[comment_id]

    # 检查权限
    if comment["user_id"] != current_user_id:
        raise HTTPException(
            status_code=403,
            detail="没有权限删除此评论"
        )

    # 检查是否有回复
    if comment["replies"] and delete_method == "hard":
        raise HTTPException(
            status_code=400,
            detail="评论有回复，不能硬删除，请使用软删除或隐藏"
        )

    deleted_items = []

    if delete_method == "hard":
        # 硬删除：完全移除
        deleted_comment = comments_db.pop(comment_id)
        deleted_items.append(deleted_comment)

    elif delete_method == "soft":
        # 软删除：标记为已删除
        comment["status"] = "deleted"
        comment["deleted_at"] = datetime.now()
        deleted_items.append(comment)

    elif delete_method == "hide":
        # 隐藏：用户看不到但数据还在
        comment["status"] = "hidden"
        comment["hidden_at"] = datetime.now()
        deleted_items.append(comment)

    return {
        "message": f"评论{delete_method}删除成功",
        "comment_id": comment_id,
        "delete_method": delete_method,
        "deleted_items": deleted_items,
        "deleted_at": datetime.now()
    }
```

## 🧪 测试 DELETE 方法

### 使用 curl 测试

```bash
# 简单删除
curl -X DELETE "http://127.0.0.1:8000/users/3"

# 强制删除
curl -X DELETE "http://127.0.0.1:8000/users/1?force=true"

# 批量删除
curl -X DELETE "http://127.0.0.1:8000/users?user_ids=2&user_ids=3&confirm=true"

# 软删除
curl -X DELETE "http://127.0.0.1:8000/products/1/soft?deleted_by=admin&reason=过期产品"

# 检查是否可以删除
curl -X DELETE "http://127.0.0.1:8000/users/1/check"

# 级联删除
curl -X DELETE "http://127.0.0.1:8000/users/1/cascade?delete_orders=true&delete_reviews=true&backup_data=true"
```

### 使用 Python requests 测试

```python
import requests

# 检查删除安全性
response = requests.delete("http://127.0.0.1:8000/users/1/check")
check_result = response.json()

if check_result["can_delete"]:
    print("可以安全删除")
else:
    print(f"无法删除，原因: {check_result['reasons']}")
    print(f"警告: {check_result['warnings']}")

# 执行删除
if check_result["can_delete"]:
    response = requests.delete(
        "http://127.0.0.1:8000/users/1",
        params={"confirm": True}
    )
    print(f"删除结果: {response.json()}")
```

## ✅ 练习

### 练习 1：实现完整的博客删除系统
```python
# 实现以下功能：
# DELETE /posts/{id} - 删除文章（支持软删除）
# DELETE /posts/{id}/hard - 硬删除文章
# POST /posts/{id}/restore - 恢复删除的文章
# DELETE /posts/{id}/check - 检查是否可以删除
# DELETE /posts/batch - 批量删除文章
```

### 练习 2：实现电商产品删除系统
```python
# 实现以下功能：
# DELETE /products/{id} - 删除产品
# DELETE /products/{id}/variants - 删除产品变体
# DELETE /categories/{id} - 删除分类（检查是否有产品）
# DELETE /reviews/{id} - 删除评价
# DELETE /cart/items/{id} - 删除购物车项目
```

### 练习 3：实现数据归档系统
```python
# 实现以下功能：
# DELETE /logs/{date} - 归档日志数据
# DELETE /analytics/old - 归档旧的分析数据
# DELETE /temp/files - 清理临时文件
# DELETE /cache/expired - 清理过期缓存
```

## 🔍 常见问题

### Q: 如何处理删除操作的权限？
A: 在删除前检查用户权限，只有资源的所有者或管理员才能删除。

### Q: 软删除和硬删除如何选择？
A: 重要的业务数据使用软删除，临时数据可以使用硬删除。

### Q: 如何处理级联删除？
A: 在删除前检查依赖关系，提供选项让用户选择是否同时删除相关数据。

### Q: 删除操作如何保证数据安全？
A: 实施备份机制、权限检查、操作日志和确认机制。

### Q: 如何恢复误删的数据？
A: 使用软删除、定期备份、回收站机制或数据库事务。

## 🎉 总结

通过本节学习，你已经掌握：
- ✅ 理解 DELETE 方法的概念和用途
- ✅ 实现基本的资源删除功能
- ✅ 软删除和硬删除的区别和应用
- ✅ 批量删除操作
- ✅ 级联删除和安全检查
- ✅ 实际业务场景的删除处理
- ✅ 删除操作的最佳实践

## 🚀 下一步

现在你掌握了 DELETE 方法，让我们学习 [PATCH 方法的使用](03_PATCH方法.md)！

---

**💡 小贴士**：删除操作是不可逆的，一定要谨慎！在生产环境中，建议优先使用软删除，并实施完善的备份和恢复机制。记住要检查权限和依赖关系，避免意外删除重要数据！