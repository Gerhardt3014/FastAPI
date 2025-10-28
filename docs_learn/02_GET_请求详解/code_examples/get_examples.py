"""
FastAPI GET 请求综合示例
展示路径参数、查询参数、数据验证等各种 GET 请求用法
"""

from fastapi import FastAPI, Query, Path, HTTPException, status
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict
from datetime import datetime, date
import re

app = FastAPI(
    title="GET 请求示例 API",
    description="演示 FastAPI 中 GET 请求的各种用法",
    version="1.0.0"
)

# 模拟数据库数据
users_db = [
    {"id": 1, "name": "张三", "age": 25, "city": "北京", "email": "zhangsan@example.com"},
    {"id": 2, "name": "李四", "age": 30, "city": "上海", "email": "lisi@example.com"},
    {"id": 3, "name": "王五", "age": 28, "city": "广州", "email": "wangwu@example.com"},
    {"id": 4, "name": "赵六", "age": 35, "city": "深圳", "email": "zhaoliu@example.com"}
]

products_db = [
    {"id": 1, "name": "笔记本电脑", "price": 5999, "category": "电子产品", "brand": "联想", "stock": 10},
    {"id": 2, "name": "无线鼠标", "price": 99, "category": "电子产品", "brand": "罗技", "stock": 50},
    {"id": 3, "name": "机械键盘", "price": 299, "category": "电子产品", "brand": "雷蛇", "stock": 25},
    {"id": 4, "name": "Python 书籍", "price": 89, "category": "图书", "brand": "人民邮电", "stock": 15},
    {"id": 5, "name": "咖啡杯", "price": 29, "category": "生活用品", "brand": "无印良品", "stock": 100}
]

# ============ 基础 GET 请求示例 ============

@app.get("/")
async def root():
    """API 根路径"""
    return {
        "message": "欢迎使用 GET 请求示例 API",
        "endpoints": {
            "users": "/users",
            "products": "/products",
            "docs": "/docs"
        },
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "健康",
        "timestamp": datetime.now().isoformat(),
        "database": "连接正常",
        "users_count": len(users_db),
        "products_count": len(products_db)
    }

# ============ 路径参数示例 ============

@app.get("/users/{user_id}")
async def get_user(user_id: int = Path(..., ge=1, description="用户ID必须大于0")):
    """根据 ID 获取用户信息"""
    user = next((u for u in users_db if u["id"] == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="用户未找到")
    return user

@app.get("/users/{user_id}/profile")
async def get_user_profile(user_id: int):
    """获取用户详细资料"""
    user = next((u for u in users_db if u["id"] == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="用户未找到")

    return {
        "基本信息": user,
        "扩展信息": {
            "注册时间": "2023-01-15",
            "最后登录": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "会员等级": "VIP",
            "积分": 1250
        }
    }

@app.get("/products/{product_id}")
async def get_product(product_id: int):
    """根据 ID 获取产品信息"""
    product = next((p for p in products_db if p["id"] == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="产品未找到")

    return {
        **product,
        "available": product["stock"] > 0,
        "discount": 0.1 if product["price"] > 100 else 0
    }

@app.get("/categories/{category_name}/products")
async def get_products_by_category(category_name: str):
    """根据分类获取产品列表"""
    products = [p for p in products_db if p["category"] == category_name]
    if not products:
        raise HTTPException(status_code=404, detail="分类未找到")

    return {
        "category": category_name,
        "products": products,
        "count": len(products)
    }

# ============ 查询参数示例 ============

@app.get("/users")
async def get_users(
    page: int = Query(1, ge=1, description="页码"),
    limit: int = Query(10, ge=1, le=100, description="每页数量"),
    city: Optional[str] = Query(None, description="城市筛选"),
    min_age: Optional[int] = Query(None, ge=0, description="最小年龄"),
    max_age: Optional[int] = Query(None, ge=0, description="最大年龄"),
    search: Optional[str] = Query(None, min_length=1, description="搜索关键词"),
    sort_by: str = Query("id", regex=r"^(id|name|age)$", description="排序字段"),
    order: str = Query("asc", regex=r"^(asc|desc)$", description="排序方向")
):
    """获取用户列表，支持分页、搜索、筛选、排序"""

    # 筛选
    filtered_users = users_db.copy()

    if city:
        filtered_users = [u for u in filtered_users if u["city"] == city]

    if min_age is not None:
        filtered_users = [u for u in filtered_users if u["age"] >= min_age]

    if max_age is not None:
        filtered_users = [u for u in filtered_users if u["age"] <= max_age]

    if search:
        search_lower = search.lower()
        filtered_users = [
            u for u in filtered_users
            if search_lower in u["name"].lower()
            or search_lower in u["email"].lower()
        ]

    # 排序
    reverse = order == "desc"
    filtered_users.sort(key=lambda x: x[sort_by], reverse=reverse)

    # 分页
    total = len(filtered_users)
    start = (page - 1) * limit
    end = start + limit
    paginated_users = filtered_users[start:end]

    return {
        "users": paginated_users,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        },
        "filters": {
            "city": city,
            "age_range": {"min": min_age, "max": max_age},
            "search": search
        },
        "sorting": {
            "sort_by": sort_by,
            "order": order
        }
    }

@app.get("/products")
async def get_products(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    category: Optional[str] = Query(None),
    brand: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    in_stock: bool = Query(True),
    search: Optional[str] = Query(None)
):
    """获取产品列表，完整的筛选功能"""

    # 验证价格范围
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=400,
            detail="最低价格不能高于最高价格"
        )

    # 筛选
    filtered_products = products_db.copy()

    if category:
        filtered_products = [p for p in filtered_products if p["category"] == category]

    if brand:
        filtered_products = [p for p in filtered_products if p["brand"] == brand]

    if min_price is not None:
        filtered_products = [p for p in filtered_products if p["price"] >= min_price]

    if max_price is not None:
        filtered_products = [p for p in filtered_products if p["price"] <= max_price]

    if in_stock:
        filtered_products = [p for p in filtered_products if p["stock"] > 0]

    if search:
        search_lower = search.lower()
        filtered_products = [
            p for p in filtered_products
            if search_lower in p["name"].lower()
            or search_lower in p["brand"].lower()
        ]

    # 分页
    total = len(filtered_products)
    start = (page - 1) * limit
    end = start + limit
    paginated_products = filtered_products[start:end]

    return {
        "products": paginated_products,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        },
        "filters": {
            "category": category,
            "brand": brand,
            "price_range": {"min": min_price, "max": max_price},
            "in_stock": in_stock,
            "search": search
        }
    }

# ============ 复杂数据验证示例 ============

class DateRange(BaseModel):
    start_date: date
    end_date: date

    @validator('end_date')
    def end_date_after_start_date(cls, v, values):
        if 'start_date' in values and v <= values['start_date']:
            raise ValueError('结束日期必须晚于开始日期')
        return v

@app.get("/reports/sales")
async def get_sales_report(
    date_range: DateRange,
    group_by: str = Query("day", regex=r"^(day|week|month)$"),
    format: str = Query("json", regex=r"^(json|csv|excel)$")
):
    """生成销售报表，带复杂数据验证"""

    return {
        "date_range": date_range.dict(),
        "group_by": group_by,
        "format": format,
        "report_data": {
            "total_sales": 125000.50,
            "total_orders": 342,
            "average_order": 365.50
        },
        "generated_at": datetime.now().isoformat()
    }

# ============ 搜索和统计示例 ============

@app.get("/search")
async def search_all(
    q: str = Query(..., min_length=1, max_length=100, description="搜索关键词"),
    type: str = Query("all", regex=r"^(all|users|products)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50)
):
    """全局搜索功能"""

    q_lower = q.lower()
    results = []

    if type in ["all", "users"]:
        user_results = [
            {**user, "type": "user"}
            for user in users_db
            if q_lower in user["name"].lower()
            or q_lower in user["email"].lower()
        ]
        results.extend(user_results)

    if type in ["all", "products"]:
        product_results = [
            {**product, "type": "product"}
            for product in products_db
            if q_lower in product["name"].lower()
            or q_lower in product["brand"].lower()
            or q_lower in product["category"].lower()
        ]
        results.extend(product_results)

    # 分页
    total = len(results)
    start = (page - 1) * limit
    end = start + limit
    paginated_results = results[start:end]

    return {
        "query": q,
        "type": type,
        "results": paginated_results,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }

@app.get("/stats")
async def get_stats():
    """获取系统统计信息"""

    # 用户统计
    user_cities = {}
    user_age_sum = 0
    for user in users_db:
        city = user["city"]
        user_cities[city] = user_cities.get(city, 0) + 1
        user_age_sum += user["age"]

    # 产品统计
    product_categories = {}
    total_value = 0
    total_stock = 0
    for product in products_db:
        category = product["category"]
        product_categories[category] = product_categories.get(category, 0) + 1
        total_value += product["price"] * product["stock"]
        total_stock += product["stock"]

    return {
        "用户统计": {
            "总用户数": len(users_db),
            "平均年龄": user_age_sum / len(users_db),
            "城市分布": user_cities
        },
        "产品统计": {
            "总产品数": len(products_db),
            "分类分布": product_categories,
            "总库存价值": total_value,
            "总库存数量": total_stock
        },
        "系统信息": {
            "数据更新时间": datetime.now().isoformat(),
            "API版本": "1.0.0"
        }
    }

# ============ 混合路径参数和查询参数示例 ============

@app.get("/users/{user_id}/orders")
async def get_user_orders(
    user_id: int = Path(..., ge=1),
    status: Optional[str] = Query(None, regex=r"^(pending|completed|cancelled)$"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50)
):
    """获取用户订单列表"""

    # 验证用户存在
    user = next((u for u in users_db if u["id"] == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="用户未找到")

    # 模拟订单数据
    orders = [
        {"id": 1001, "user_id": user_id, "status": "completed", "amount": 299.99, "date": "2024-01-15"},
        {"id": 1002, "user_id": user_id, "status": "pending", "amount": 599.99, "date": "2024-01-20"},
        {"id": 1003, "user_id": user_id, "status": "completed", "amount": 89.99, "date": "2024-01-25"}
    ]

    # 筛选
    if status:
        orders = [o for o in orders if o["status"] == status]

    if start_date:
        orders = [o for o in orders if o["date"] >= start_date.isoformat()]

    if end_date:
        orders = [o for o in orders if o["date"] <= end_date.isoformat()]

    # 分页
    total = len(orders)
    start = (page - 1) * limit
    end = start + limit
    paginated_orders = orders[start:end]

    return {
        "user": user,
        "orders": paginated_orders,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        },
        "filters": {
            "status": status,
            "date_range": {
                "start": start_date,
                "end": end_date
            }
        }
    }

# ============ 启动信息 ============

@app.on_event("startup")
async def startup_event():
    """应用启动时的初始化"""
    print("🚀 GET 请求示例 API 启动成功！")
    print(f"📊 模拟数据：{len(users_db)} 个用户，{len(products_db)} 个产品")
    print("📖 访问 http://127.0.0.1:8000/docs 查看交互式文档")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

"""
启动命令：
uvicorn get_examples:app --reload

测试端点：
- 根路径：http://127.0.0.1:8000/
- 健康检查：http://127.0.0.1:8000/health
- 用户列表：http://127.0.0.1:8000/users?page=1&limit=5
- 产品搜索：http://127.0.0.1:8000/products?search=笔记本&min_price=100
- 用户详情：http://127.0.0.1:8000/users/1
- 统计信息：http://127.0.0.1:8000/stats
- 全局搜索：http://127.0.0.1:8000/search?q=张三
- 用户订单：http://127.0.0.1:8000/users/1/orders?status=completed

这个示例展示了：
1. 基础 GET 请求
2. 路径参数的使用和验证
3. 查询参数的各种用法
4. 复杂数据验证
5. 分页、搜索、筛选功能
6. 混合路径参数和查询参数
7. 错误处理
8. 统计和聚合功能
"""