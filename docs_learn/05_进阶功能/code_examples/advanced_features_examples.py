"""
FastAPI 进阶功能综合示例
展示中间件、依赖注入、错误处理等高级特性的完整用法
"""

from fastapi import FastAPI, Request, Response, HTTPException, status, Depends, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict, List, Any, Union
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
import asyncio
import time
import uuid
import hashlib
import logging
import traceback
from enum import Enum

app = FastAPI(
    title="FastAPI 进阶功能示例",
    description="演示中间件、依赖注入、错误处理等高级特性",
    version="1.0.0"
)

# ============ 数据模型 ============

class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"

class User(BaseModel):
    id: int
    username: str = Field(..., min_length=3, max_length=20)
    email: EmailStr
    role: UserRole = UserRole.USER
    is_active: bool = True
    created_at: datetime
    last_login: Optional[datetime] = None

class Product(BaseModel):
    id: int
    name: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0)
    description: Optional[str] = None
    category: str
    in_stock: int = Field(..., ge=0)

class APIResponse(BaseModel):
    success: bool = True
    message: str = "操作成功"
    data: Optional[Any] = None
    errors: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)

# ============ 数据库模拟 ============

# 模拟数据库
users_db = {
    1: User(
        id=1,
        username="admin",
        email="admin@example.com",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime(2024, 1, 1)
    ),
    2: User(
        id=2,
        username="user1",
        email="user1@example.com",
        role=UserRole.USER,
        is_active=True,
        created_at=datetime(2024, 1, 2)
    )
}

products_db = {
    1: Product(
        id=1,
        name="笔记本电脑",
        price=5999.99,
        description="高性能笔记本电脑",
        category="电子产品",
        in_stock=50
    ),
    2: Product(
        id=2,
        name="无线鼠标",
        price=99.99,
        description="舒适的无线鼠标",
        category="电子产品",
        in_stock=100
    )
}

# ============ 中间件 ============

# 请求ID中间件
async def request_id_middleware(request: Request, call_next):
    """为每个请求生成唯一ID"""
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id

    return response

# 日志中间件
async def logging_middleware(request: Request, call_next):
    """记录请求日志"""
    start_time = time.time()

    print(f"[{datetime.now().isoformat()}] {request.method} {request.url} - 开始")

    response = await call_next(request)

    process_time = time.time() - start_time

    print(f"[{datetime.now().isoformat()}] {request.method} {request.url} - "
          f"状态码: {response.status_code} - 耗时: {process_time:.4f}s")

    response.headers["X-Process-Time"] = str(process_time)

    return response

# 安全中间件
async def security_middleware(request: Request, call_next):
    """安全检查中间件"""
    # 检查 User-Agent
    user_agent = request.headers.get("User-Agent", "")
    if not user_agent or len(user_agent) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无效的 User-Agent"
        )

    response = await call_next(request)

    # 添加安全响应头
    security_headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block"
    }

    for header, value in security_headers.items():
        response.headers[header] = value

    return response

# 限流中间件
class RateLimiter:
    def __init__(self):
        self.requests: Dict[str, List[float]] = {}
        self.max_requests = 100
        self.time_window = 60

    def is_allowed(self, client_ip: str) -> bool:
        now = time.time()

        # 清理过期请求
        if client_ip in self.requests:
            self.requests[client_ip] = [
                req_time for req_time in self.requests[client_ip]
                if now - req_time < self.time_window
            ]
        else:
            self.requests[client_ip] = []

        # 检查是否超过限制
        if len(self.requests[client_ip]) >= self.max_requests:
            return False

        # 记录新请求
        self.requests[client_ip].append(now)
        return True

rate_limiter = RateLimiter()

async def rate_limit_middleware(request: Request, call_next):
    """限流中间件"""
    client_ip = request.client.host if request.client else "unknown"

    if not rate_limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="请求过于频繁，请稍后再试"
        )

    return await call_next(request)

# 添加中间件
app.middleware("http")(request_id_middleware)
app.middleware("http")(logging_middleware)
app.middleware("http")(security_middleware)
app.middleware("http")(rate_limit_middleware)

# 添加内置中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ============ 依赖注入系统 ============

# 数据库连接依赖
class DatabaseConnection:
    def __init__(self):
        self.connection_id = id(self)
        self.created_at = time.time()

async def get_database_connection():
    """获取数据库连接"""
    return DatabaseConnection()

# 用户认证依赖
class TokenData(BaseModel):
    username: str
    role: UserRole

async def get_current_user(
    authorization: Optional[str] = Header(None)
) -> User:
    """获取当前用户"""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供认证信息"
        )

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("无效的认证方案")

        # 简化的token验证（实际应该使用JWT）
        if token == "admin_token":
            return users_db[1]  # admin用户
        elif token == "user_token":
            return users_db[2]  # 普通用户
        else:
            raise ValueError("无效的token")

    except (ValueError, IndexError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证信息"
        )

# 权限验证依赖
def require_permission(permission: str):
    """权限验证装饰器工厂"""
    def permission_dependency(current_user: User = Depends(get_current_user)):
        if current_user.role == UserRole.GUEST:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )

        if permission == "admin" and current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="需要管理员权限"
            )

        return current_user

    return permission_dependency

# 查询参数依赖
class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    limit: int = Field(10, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit

async def get_pagination_params(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100)
) -> PaginationParams:
    """获取分页参数"""
    return PaginationParams(page=page, limit=limit)

# 服务依赖
class UserService:
    def __init__(self, db: DatabaseConnection):
        self.db = db

    def get_user(self, user_id: int) -> Optional[User]:
        return users_db.get(user_id)

    def get_users(self) -> List[User]:
        return list(users_db.values())

async def get_user_service(
    db: DatabaseConnection = Depends(get_database_connection)
) -> UserService:
    """获取用户服务"""
    return UserService(db)

class ProductService:
    def __init__(self, db: DatabaseConnection):
        self.db = db

    def get_product(self, product_id: int) -> Optional[Product]:
        return products_db.get(product_id)

    def get_products(self) -> List[Product]:
        return list(products_db.values())

async def get_product_service(
    db: DatabaseConnection = Depends(get_database_connection)
) -> ProductService:
    """获取产品服务"""
    return ProductService(db)

# ============ 错误处理 ============

# 自定义异常类
class BusinessError(Exception):
    def __init__(self, message: str, code: str = None):
        self.message = message
        self.code = code
        super().__init__(message)

class ValidationError(Exception):
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"验证错误在 {field}: {message}")

# 自定义异常处理器
@app.exception_handler(BusinessError)
async def business_error_handler(request: Request, exc: BusinessError):
    """处理业务错误"""
    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error": "Business Error",
            "message": exc.message,
            "code": exc.code,
            "request_id": getattr(request.state, "request_id", None),
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError):
    """处理验证错误"""
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Validation Error",
            "message": exc.message,
            "field": exc.field,
            "request_id": getattr(request.state, "request_id", None),
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(request: Request, exc: RequestValidationError):
    """处理请求验证错误"""
    errors = []
    for error in exc.errors():
        field = '.'.join(str(loc) for loc in error['loc'])
        errors.append({
            "field": field,
            "message": error['msg'],
            "type": error['type']
        })

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Request Validation Error",
            "message": "请求验证失败",
            "details": errors,
            "request_id": getattr(request.state, "request_id", None),
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    print(f"未处理的异常: {exc}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal Server Error",
            "message": "服务器内部错误",
            "request_id": getattr(request.state, "request_id", None),
            "timestamp": datetime.now().isoformat()
        }
    )

# ============ API 路由 ============

@app.get("/")
async def root():
    """根路径"""
    return APIResponse(
        message="FastAPI 进阶功能示例 API",
        data={
            "features": [
                "中间件系统",
                "依赖注入",
                "错误处理",
                "安全控制",
                "请求限流"
            ]
        }
    )

@app.get("/health")
async def health_check():
    """健康检查"""
    return APIResponse(
        message="服务健康",
        data={
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0"
        }
    )

# 用户相关端点
@app.get("/users/me", response_model=APIResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """获取当前用户信息"""
    return APIResponse(
        message="获取用户信息成功",
        data={
            "user": current_user.dict(),
            "last_login": datetime.now().isoformat()
        }
    )

@app.get("/users", response_model=APIResponse)
async def get_users(
    pagination: PaginationParams = Depends(get_pagination_params),
    user_service: UserService = Depends(get_user_service),
    _: User = Depends(require_permission("user"))
):
    """获取用户列表"""
    users = user_service.get_users()

    # 分页处理
    start = pagination.offset
    end = start + pagination.limit
    paginated_users = users[start:end]

    return APIResponse(
        message="获取用户列表成功",
        data={
            "users": [user.dict() for user in paginated_users],
            "pagination": {
                "page": pagination.page,
                "limit": pagination.limit,
                "total": len(users),
                "pages": (len(users) + pagination.limit - 1) // pagination.limit
            }
        }
    )

@app.get("/users/{user_id}", response_model=APIResponse)
async def get_user(
    user_id: int,
    user_service: UserService = Depends(get_user_service),
    _: User = Depends(require_permission("user"))
):
    """获取指定用户信息"""
    user = user_service.get_user(user_id)

    if not user:
        raise BusinessError(
            message=f"用户 {user_id} 不存在",
            code="USER_NOT_FOUND"
        )

    return APIResponse(
        message="获取用户成功",
        data={"user": user.dict()}
    )

# 产品相关端点
@app.get("/products", response_model=APIResponse)
async def get_products(
    pagination: PaginationParams = Depends(get_pagination_params),
    product_service: ProductService = Depends(get_product_service)
):
    """获取产品列表"""
    products = product_service.get_products()

    # 分页处理
    start = pagination.offset
    end = start + pagination.limit
    paginated_products = products[start:end]

    return APIResponse(
        message="获取产品列表成功",
        data={
            "products": [product.dict() for product in paginated_products],
            "pagination": {
                "page": pagination.page,
                "limit": pagination.limit,
                "total": len(products),
                "pages": (len(products) + pagination.limit - 1) // pagination.limit
            }
        }
    )

@app.get("/products/{product_id}", response_model=APIResponse)
async def get_product(
    product_id: int,
    product_service: ProductService = Depends(get_product_service)
):
    """获取指定产品信息"""
    product = product_service.get_product(product_id)

    if not product:
        raise BusinessError(
            message=f"产品 {product_id} 不存在",
            code="PRODUCT_NOT_FOUND"
        )

    return APIResponse(
        message="获取产品成功",
        data={"product": product.dict()}
    )

# 管理员端点
@app.get("/admin/stats", response_model=APIResponse)
async def get_admin_stats(
    user_service: UserService = Depends(get_user_service),
    product_service: ProductService = Depends(get_product_service),
    _: User = Depends(require_permission("admin"))
):
    """获取管理员统计信息"""
    users = user_service.get_users()
    products = product_service.get_products()

    active_users = len([u for u in users if u.is_active])
    total_inventory = sum(p.in_stock for p in products)

    return APIResponse(
        message="获取统计信息成功",
        data={
            "users": {
                "total": len(users),
                "active": active_users,
                "inactive": len(users) - active_users
            },
            "products": {
                "total": len(products),
                "total_inventory": total_inventory
            },
            "generated_at": datetime.now().isoformat()
        }
    )

# 错误测试端点
@app.get("/errors/business")
async def test_business_error():
    """测试业务错误"""
    raise BusinessError(
        message="这是一个业务错误",
        code="TEST_BUSINESS_ERROR"
    )

@app.get("/errors/validation")
async def test_validation_error():
    """测试验证错误"""
    raise ValidationError(
        field="test_field",
        message="这是一个验证错误"
    )

@app.get("/errors/unhandled")
async def test_unhandled_error():
    """测试未处理的错误"""
    raise ValueError("这是一个未处理的错误")

# ============ 启动信息 ============

@app.on_event("startup")
async def startup_event():
    """应用启动时的初始化"""
    print("🚀 FastAPI 进阶功能示例 API 启动成功！")
    print("✅ 功能特性:")
    print("   - 请求ID追踪")
    print("   - 请求日志记录")
    print("   - 安全头设置")
    print("   - 请求限流")
    print("   - CORS 支持")
    print("   - GZip 压缩")
    print("   - 依赖注入")
    print("   - 错误处理")
    print("   - 权限控制")
    print("📖 访问 http://127.0.0.1:8000/docs 查看交互式文档")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

"""
启动命令：
uvicorn advanced_features_examples:app --reload

测试端点：
- GET / - API 根路径
- GET /health - 健康检查
- GET /users/me - 获取当前用户（需要认证头: Authorization: Bearer admin_token）
- GET /users - 获取用户列表（需要认证）
- GET /users/1 - 获取指定用户
- GET /products - 获取产品列表
- GET /products/1 - 获取指定产品
- GET /admin/stats - 管理员统计（需要 admin 权限）
- GET /errors/business - 测试业务错误
- GET /errors/validation - 测试验证错误
- GET /errors/unhandled - 测试未处理错误

认证示例：
curl -H "Authorization: Bearer admin_token" http://127.0.0.1:8000/users/me

这个示例展示了：
1. 中间件系统：
   - 请求ID追踪
   - 日志记录
   - 安全检查
   - 请求限流
   - CORS 和 GZip

2. 依赖注入：
   - 数据库连接
   - 用户认证
   - 权限验证
   - 分页参数
   - 服务层

3. 错误处理：
   - 自定义异常
   - 异常处理器
   - 统一错误响应
   - 全局异常捕获

4. 实际应用：
   - 用户管理
   - 产品管理
   - 权限控制
   - 统计信息
"""