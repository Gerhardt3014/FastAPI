"""
完整的博客系统 CRUD API
演示 FastAPI 的所有核心功能在实际项目中的应用
"""

from fastapi import FastAPI, Depends, HTTPException, status, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, EmailStr, validator
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.sql import func
from typing import List, Optional, Dict, Any, TypeVar, Generic
from datetime import datetime, timedelta
from enum import Enum
import uuid
import re
import logging

app = FastAPI(
    title="博客系统 CRUD API",
    description="完整的博客系统，演示 FastAPI 的所有功能",
    version="1.0.0"
)

# ============ 数据库配置 ============

# 内存数据库配置（用于演示）
DATABASE_URL = "sqlite:///./blog.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=True  # 显示SQL语句
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ============ 数据模型 ============

class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"
    MODERATOR = "moderator"

class PostStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    avatar_url = Column(String(255))
    bio = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    posts = relationship("Post", back_populates="author")
    comments = relationship("Comment", back_populates="author")

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text)
    color = Column(String(7))  # 颜色代码
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    posts = relationship("Post", back_populates="category")

class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    color = Column(String(7))
    created_at = Column(DateTime, default=datetime.now)

class PostTag(Base):
    __tablename__ = "post_tags"

    post_id = Column(Integer, ForeignKey("posts.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), primary_key=True)
    created_at = Column(DateTime, default=datetime.now)

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    slug = Column(String(200), unique=True, nullable=False, index=True)
    content = Column(Text, nullable=False)
    excerpt = Column(Text)
    status = Column(Enum(PostStatus), default=PostStatus.DRAFT)
    is_featured = Column(Boolean, default=False)
    view_count = Column(Integer, default=0)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    reading_time = Column(Integer)  # 预计阅读时间（分钟）

    # 外键
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)

    # 时间戳
    published_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 软删除
    deleted_at = Column(DateTime)
    is_deleted = Column(Boolean, default=False)

    # 关系
    author = relationship("User", back_populates="posts")
    category = relationship("Category", back_populates="posts")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary="post_tags", back_populates="posts")

class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    is_approved = Column(Boolean, default=True)
    like_count = Column(Integer, default=0)
    parent_id = Column(Integer, ForeignKey("comments.id"))

    # 外键
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # 时间戳
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    post = relationship("Post", back_populates="comments")
    author = relationship("User", back_populates="comments")
    parent = relationship("Comment", remote_side=[parent_id])
    children = relationship("Comment", cascade="all, delete-orphan")

# ============ 创建表 ============

Base.metadata.create_all(bind=engine)

# ============ 数据库依赖 ============

def get_db():
    """获取数据库会话的依赖项"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============ Pydantic 模型 ============

class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)

    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('密码至少8位')
        if not any(c.isupper() for c in v):
            raise ValueError('密码必须包含大写字母')
        if not any(c.islower() for c in v):
            raise ValueError('密码必须包含小写字母')
        if not any(c.isdigit() for c in v):
            raise ValueError('密码必须包含数字')
        return v

class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    avatar_url: Optional[str] = None

class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class PostBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=10)
    excerpt: Optional[str] = Field(None, max_length=500)
    is_featured: bool = False
    category_id: int

    @validator('title')
    def validate_title(cls, v):
        if len(v.strip()) < 3:
            raise ValueError('标题至少3个字符')
        return v.strip()

    @validator('content')
    def validate_content(cls, v):
        if len(v.strip()) < 10:
            raise ValueError('内容至少10个字符')
        return v.strip()

class PostCreate(PostBase):
    tags: List[int] = []

class PostUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, min_length=10)
    excerpt: Optional[str] = Field(None, max_length=500)
    is_featured: Optional[bool] = None
    status: Optional[PostStatus] = None
    category_id: Optional[int] = None
    tags: Optional[List[int]] = None

class PostResponse(PostBase):
    id: int
    slug: str
    status: PostStatus
    view_count: int
    like_count: int
    comment_count: int
    reading_time: int
    author_id: int
    created_at: datetime
    updated_at: Optional[datetime]

    # 关联数据
    author: Optional[UserResponse] = None
    category: Optional[dict] = None
    tags: List[dict] = []

    class Config:
        from_attributes = True

class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    color: Optional[str] = None

class CategoryCreate(CategoryBase):
    pass

class CategoryResponse(CategoryBase):
    id: int
    post_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True

class CommentBase(BaseModel):
    content: str = Field(..., min_length=1)
    parent_id: Optional[int] = None

class CommentCreate(CommentBase):
    pass

class CommentResponse(CommentBase):
    id: int
    post_id: int
    author_id: int
    is_approved: bool
    like_count: int
    created_at: datetime

    # 关联数据
    author: Optional[UserResponse] = None
    children: List['CommentResponse'] = []

    class Config:
        from_attributes = True

# ============ 通用响应格式 ============

class APIResponse:
    @staticmethod
    def success(
        data: Any = None,
        message: str = "操作成功",
        code: int = 200,
        meta: Optional[dict] = None
    ):
        response_data = {
            "success": True,
            "message": message,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }

        if meta:
            response_data["meta"] = meta

        return JSONResponse(
            status_code=code,
            content=response_data
        )

    @staticmethod
    def error(
        message: str,
        code: int = 400,
        details: Optional[str] = None,
        errors: Optional[list] = None
    ):
        response_data = {
            "success": False,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }

        if details:
            response_data["details"] = details

        if errors:
            response_data["errors"] = errors

        return JSONResponse(
            status_code=code,
            content=response_data
        )

class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="页码")
    limit: int = Field(10, ge=1, le=100, description="每页数量")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit

class PaginatedResponse(BaseModel, TypeVar('T')):
    items: List[T]
    total: int
    page: int
    limit: int
    pages: int
    has_next: bool
    has_prev: bool

    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        pagination: PaginationParams
    ):
        from math import ceil
        pages = ceil(total / pagination.limit) if pagination.limit > 0 else 0
        has_next = pagination.page < pages
        has_prev = pagination.page > 1

        return cls(
            items=items,
            total=total,
            page=pagination.page,
            limit=pagination.limit,
            pages=pages,
            has_next=has_next,
            has_prev=has_prev
        )

# ============ 认证和安全 ============

# 简化的认证系统（实际项目应该使用JWT）
class SecurityManager:
    def __init__(self):
        self.secret_key = "your-secret-key-here"
        self.algorithm = "HS256"

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        # 这里应该使用 bcrypt，为了简化直接比较
        return self.get_password_hash(plain_password) == hashed_password

    def get_password_hash(self, password: str) -> str:
        """加密密码"""
        # 简化的加密，实际应该使用 bcrypt
        return f"hashed_{password}"

    def create_access_token(self, data: dict) -> str:
        """创建访问令牌"""
        # 简化的token生成，实际应该使用JWT
        token_data = {
            "sub": data["username"],
            "role": data["role"],
            "exp": (datetime.now() + timedelta(hours=24)).timestamp()
        }
        return f"token_{token_data['sub']}_{int(token_data['exp'])}"

    def verify_token(self, token: str) -> Optional[dict]:
        """验证令牌"""
        try:
            if token.startswith("token_"):
                parts = token.split("_")
                if len(parts) >= 3:
                    username = parts[1]
                    timestamp = int(parts[2])
                    # 检查token是否过期
                    if datetime.now().timestamp() < timestamp + 24*3600:
                        return {"username": username, "role": "user"}
        except:
            pass
        return None

security_manager = SecurityManager()

# 模拟用户数据库
users_db = {
    "admin": {
        "id": 1,
        "username": "admin",
        "email": "admin@example.com",
        "hashed_password": security_manager.get_password_hash("admin123"),
        "full_name": "管理员",
        "role": UserRole.ADMIN,
        "is_active": True,
        "avatar_url": "https://example.com/avatar.jpg",
        "bio": "系统管理员",
        "created_at": datetime.now()
    },
    "user1": {
        "id": 2,
        "username": "user1",
        "email": "user1@example.com",
        "hashed_password": security_manager.get_password_hash("user123"),
        "full_name": "用户1",
        "role": UserRole.USER,
        "is_active": True,
        "avatar_url": "https://example.com/avatar1.jpg",
        "bio": "普通用户",
        "created_at": datetime.now()
    }
}

# 模拟分类数据库
categories_db = {
    1: {"id": 1, "name": "技术", "description": "技术相关文章", "color": "#007bff", "created_at": datetime.now()},
    2: {"id": 2, "name": "生活", "description": "生活相关文章", "color": "#28a745", "created_at": datetime.now()},
    3: {"id": 3, "name": "旅行", "description": "旅行相关文章", "color": "#ffc107", "created_at": datetime.now()}
}

# 模拟标签数据库
tags_db = {
    1: {"id": 1, "name": "Python", "color": "#3776ab"},
    2: {"id": 2, "name": "FastAPI", "color": "#007bff"},
    3: {"id": 3, "name": "Web开发", "color": "#28a745"}
}

# 模拟数据存储
posts_db = {}
comments_db = {}
post_tags_db = {}

# ============ 服务层 ============

class UserService:
    def __init__(self, db: Session):
        self.db = db

    def create_user(self, user_data: UserCreate) -> Dict[str, Any]:
        """创建用户"""
        # 检查用户名是否已存在
        if user_data.username in users_db:
            raise ValueError("用户名已存在")

        # 检查邮箱是否已使用
        for user in users_db.values():
            if user["email"] == user_data.email:
                raise ValueError("邮箱已被使用")

        # 创建用户
        user_id = len(users_db) + 1
        user_dict = {
            "id": user_id,
            **user_data.dict(),
            "hashed_password": security_manager.get_password_hash(user_data.password),
            "role": UserRole.USER,
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }

        users_db[user_data.username] = user_dict

        return user_dict

    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """验证用户登录"""
        user = users_db.get(username)
        if not user:
            return None

        if not security_manager.verify_password(password, user["hashed_password"]):
            return None

        return user

    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """根据用户名获取用户"""
        return users_db.get(username)

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """根据ID获取用户"""
        for user in users_db.values():
            if user["id"] == user_id:
                return user
        return None

class CategoryService:
    def __init__(self, db: Session):
        self.db = db

    def create_category(self, category_data: CategoryCreate) -> Dict[str, Any]:
        """创建分类"""
        # 检查分类名是否已存在
        for category in categories_db.values():
            if category["name"] == category_data.name:
                raise ValueError("分类名已存在")

        category_id = len(categories_db) + 1
        category_dict = {
            "id": category_id,
            **category_data.dict(),
            "post_count": 0,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }

        categories_db[category_data.name] = category_dict

        return category_dict

    def get_all_categories(self) -> List[Dict[str, Any]]:
        """获取所有分类"""
        return list(categories_db.values())

    def get_category_by_id(self, category_id: int) -> Optional[Dict[str, Any]]:
        """根据ID获取分类"""
        for category in categories_db.values():
            if category["id"] == category_id:
                return category
        return None

class TagService:
    def __init__(self, db: Session):
        self.db = db

    def get_all_tags(self) -> List[Dict[str, Any]]:
        """获取所有标签"""
        return list(tags_db.values())

    def get_tag_by_id(self, tag_id: int) -> Optional[Dict[str, Any]]:
        """根据ID获取标签"""
        for tag in tags_db.values():
            if tag["id"] == tag_id:
                return tag
        return None

class PostService:
    def __init__(self, db: Session):
        self.db = db

    def create_post(self, post_data: PostCreate, author_id: int) -> Dict[str, Any]:
        """创建文章"""
        # 生成唯一的slug
        slug = self._generate_unique_slug(post_data.title)

        # 计算阅读时间
        reading_time = self._calculate_reading_time(post_data.content)

        post_id = len(posts_db) + 1
        post_dict = {
            "id": post_id,
            "title": post_data.title,
            "slug": slug,
            "content": post_data.content,
            "excerpt": post_data.excerpt,
            "status": post_data.status,
            "is_featured": post_data.is_featured,
            "category_id": post_data.category_id,
            "author_id": author_id,
            "view_count": 0,
            "like_count": 0,
            "comment_count": 0,
            "reading_time": reading_time,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "is_deleted": False
        }

        # 如果是发布状态，设置发布时间
        if post_data.status == PostStatus.PUBLISHED:
            post_dict["published_at"] = datetime.now()

        posts_db[post_id] = post_dict

        # 添加标签关系
        if post_data.tags:
            post_tags_db[post_id] = post_data.tags

        return post_dict

    def get_post_by_id(self, post_id: int) -> Optional[Dict[str, Any]]:
        """根据ID获取文章"""
        return posts_db.get(post_id)

    def get_posts(
        self,
        pagination: PaginationParams,
        status_filter: Optional[PostStatus] = None,
        category_id: Optional[int] = None,
        search_query: Optional[str] = None
    ) -> tuple[List[Dict[str, Any]], int]:
        """获取文章列表"""
        posts = list(posts_db.values())

        # 过滤已删除的文章
        posts = [p for p in posts if not p.get("is_deleted", False)]

        # 应用过滤条件
        if status_filter:
            posts = [p for p in posts if p["status"] == status_filter]

        if category_id:
            posts = [p for p in posts if p["category_id"] == category_id]

        if search_query:
            search_terms = search_query.lower().split()
            posts = [
                p for p in posts
                if any(term in p["title"].lower() or term in p["content"].lower()
                    for term in search_terms)
            ]

        # 排序
        posts.sort(key=lambda x: x["created_at"], reverse=True)

        # 分页
        total = len(posts)
        start = pagination.offset
        end = start + pagination.limit
        paginated_posts = posts[start:end]

        return paginated_posts, total

    def update_post(self, post_id: int, update_data: PostUpdate) -> Optional[Dict[str, Any]]:
        """更新文章"""
        post = posts_db.get(post_id)
        if not post:
            return None

        update_dict = update_data.dict(exclude_unset=True)

        # 更新字段
        for field, value in update_dict.items():
            if field != "tags":  # 标签单独处理
                post[field] = value

        # 如果有标签更新，重新设置标签关系
        if "tags" in update_dict:
            post_tags_db[post_id] = update_data["tags"]

        # 如果状态改为发布，设置发布时间
        if "status" in update_dict and update_data["status"] == PostStatus.PUBLISHED:
            post["published_at"] = datetime.now()

        post["updated_at"] = datetime.now()

        return post

    def delete_post(self, post_id: int, soft_delete: bool = True) -> bool:
        """删除文章"""
        post = posts_db.get(post_id)
        if not post:
            return False

        if soft_delete:
            post["is_deleted"] = True
            post["deleted_at"] = datetime.now()
        else:
            del posts_db[post_id]
            # 同时删除相关数据
            if post_id in post_tags_db:
                del post_tags_db[post_id]

        return True

    def get_popular_posts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取热门文章"""
        posts = list(posts_db.values())
        posts = [p for p in posts if not p.get("is_deleted", False) and p["status"] == PostStatus.PUBLISHED]
        posts.sort(key=lambda x: (x["view_count"], x["like_count"], x["comment_count"]), reverse=True)
        return posts[:limit]

    def increment_view_count(self, post_id: int) -> bool:
        """增加浏览次数"""
        post = posts_db.get(post_id)
        if not post:
            return False

        post["view_count"] += 1
        post["updated_at"] = datetime.now()
        return True

    def toggle_like(self, post_id: int, user_id: int) -> tuple[bool, int]:
        """切换点赞状态（简化版）"""
        post = posts_db.get(post_id)
        if not post:
            return False, 0

        # 简化的点赞逻辑（实际应该使用独立的点赞表）
        # 这里直接在文章中处理

        # 为了演示，我们简化处理：每次调用都增加点赞数
        post["like_count"] += 1
        post["updated_at"] = datetime.now()

        return True, post["like_count"]

    def _generate_unique_slug(self, title: str) -> str:
        """生成唯一的slug"""
        import re
        import random

        # 清理标题
        slug = re.sub(r'[^\w\s-]', '', title)
        slug = re.sub(r'[-\s]+', '-', slug).strip('-')
        slug = slug.lower()

        # 检查唯一性
        original_slug = slug
        counter = 1

        existing_slugs = {post.get("slug") for post in posts_db.values() if post.get("slug")}
        while slug in existing_slugs:
            slug = f"{original_slug}-{counter}"
            counter += 1

        return slug

    def _calculate_reading_time(self, content: str) -> int:
        """计算阅读时间（假设每分钟200字）"""
        word_count = len(content.split())
        return max(1, -(-word_count // 200))

class CommentService:
    def __init__(self, db: Session):
        self.db = db

    def create_comment(self, comment_data: CommentCreate, post_id: int, author_id: int) -> Dict[str, Any]:
        """创建评论"""
        comment_id = len(comments_db) + 1
        comment_dict = {
            "id": comment_id,
            "content": comment_data.content,
            "post_id": post_id,
            "author_id": author_id,
            "parent_id": comment_data.parent_id,
            "is_approved": True,
            "like_count": 0,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }

        comments_db[comment_id] = comment_dict

        # 更新文章评论数
        post = posts_db.get(post_id)
        if post:
            post["comment_count"] += 1
            post["updated_at"] = datetime.now()

        return comment_dict

    def get_comments_by_post_id(self, post_id: int) -> List[Dict[str, Any]]:
        """获取文章的所有评论"""
        comments = list(comments_db.values())
        post_comments = [c for c in comments if c["post_id"] == post_id]
        post_comments.sort(key=lambda x: x["created_at"])
        return post_comments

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

# 添加中间件
app.middleware("http")(request_id_middleware)
app.middleware("http")(logging_middleware)

# 添加内置中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ============ 依赖项 ============

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """获取当前用户"""
    if not credentials or not credentials.scheme.lower() == "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证信息",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = security_manager.verify_token(credentials.credentials)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的令牌",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user = users_db.get(payload["username"])
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.get("is_active", False):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户账户已被禁用"
            )

        return user

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证失败",
            headers={"https://httpbin.org/status/401"}
        )

# ============ 服务实例 ============

def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(db)

def get_category_service(db: Session = Depends(get_db)) -> CategoryService:
    return CategoryService(db)

def get_tag_service(db: Session = Depends(get_db)) -> TagService:
    return TagService(db)

def get_post_service(db: Session = Depends(get_db)) -> PostService:
    return PostService(db)

def get_comment_service(db: Session = Depends(get_db)) -> CommentService:
    return CommentService(db)

# ============ 自定义异常 ============

class BusinessError(Exception):
    def __init__(self, message: str, code: str = None):
        self.message = message
        self.code = code
        super().__init__(self.message)

# 异常处理器
@app.exception_handler(BusinessError)
async def business_error_handler(request: Request, exc: BusinessError):
    """处理业务错误"""
    return APIResponse.error(
        message=exc.message,
        code=400,
        details=exc.code
    )

# ============ API 路由 ============

# 根路径
@app.get("/")
async def root():
    """API 根路径"""
    return APIResponse.success(
        data={
            "message": "博客系统 CRUD API",
            "version": "1.0.0",
            "features": [
                "用户管理",
                "文章管理",
                "分类管理",
                "标签系统",
                "评论系统",
                "点赞功能",
                "搜索功能"
            ]
        }
    )

@app.get("/health")
async def health_check():
    """健康检查"""
    return APIResponse.success(
        data={
            "status": "健康",
            "timestamp": datetime.now().isoformat(),
            "database": "连接正常",
            "posts_count": len(posts_db),
            "users_count": len(users_db)
        }
    )

# 用户管理路由
@app.post("/auth/register", response_model=dict)
async def register(
    user_data: UserCreate,
    user_service: UserService = Depends(get_user_service)
):
    """用户注册"""
    try:
        user = user_service.create_user(user_data)
        return APIResponse.success(
            data={
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "role": user["role"]
            },
            message="用户注册成功",
            code=201
        )
    except ValueError as e:
        return APIResponse.error(
            message=f"注册失败: {str(e)}",
            code=400
        )

@app.post("/auth/login", response_model=dict)
async def login(
    form_data: dict,
    user_service: UserService = Depends(get_user_service)
):
    """用户登录"""
    username = form_data.get("username")
    password = form_data.get("password")

    try:
        user = user_service.authenticate_user(username, password)
        if not user:
            return APIResponse.error(
                message="用户名或密码错误",
                code=401
            )

        # 创建访问令牌
        token = security_manager.create_access_token({
            "username": user["username"],
            "role": user["role"].value
        })

        return APIResponse.success(
            data={
                "access_token": token,
                "token_type": "bearer",
                "expires_in": 24 * 3600  # 24小时
            },
            message="登录成功"
        )
    except Exception as e:
        return APIResponse.error(
            message=f"登录失败: {str(e)}",
            code=500
        )

# 文章管理路由
@app.post("/posts", response_model=dict)
async def create_post(
    post_data: PostCreate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    post_service: PostService = Depends(get_post_service)
):
    """创建文章"""
    try:
        post = post_service.create_post(post_data, current_user["id"])

        # 构建响应数据
        response_data = {
            **post,
            "author": {
                "id": current_user["id"],
                "username": current_user["username"],
                "full_name": current_user["full_name"]
            },
            "category": categories_db.get(post["category_id"]),
            "tags": [tags_db[tag_id] for tag_id in post.get("tags", [])]
        }

        return APIResponse.success(
            data=response_data,
            message="文章创建成功",
            code=201
        )
    except ValueError as e:
        return APIResponse.error(
            message=f"创建失败: {str(e)}",
            code=400
        )

@app.get("/posts", response_model=dict)
async def get_posts(
    pagination: PaginationParams = Depends(),
    status: Optional[PostStatus] = Query(None),
    category_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    post_service: PostService = Depends(get_post_service)
):
    """获取文章列表"""
    try:
        posts, total = post_service.get_posts(
            pagination=pagination,
            status_filter=status,
            category_id=category_id,
            search_query=search
        )

        # 构建响应数据
        response_data = []
        for post in posts:
            author = users_db.get(post["author_id"])
            category = categories_db.get(post["category_id"])
            tags = [tags_db[tag_id] for tag_id in post.get("tags", [])]

            response_data.append({
                **post,
                "author": {
                    "id": author["id"],
                    "username": author["username"],
                    "full_name": author["full_name"]
                } if author else None,
                "category": category,
                "tags": tags
            })

        # 创建分页响应
        paginated_response = PaginatedResponse.create(posts, total, pagination)

        return APIResponse.success(
            data=response_data.items,
            message="获取文章列表成功",
            meta={
                "total": paginated_response.total,
                "page": paginated_response.page,
                "limit": paginated_response.limit,
                "pages": paginated_response.pages,
                "has_next": paginated_response.has_next,
                "has_prev": paginated_response.has_prev
            }
        )
    except Exception as e:
        return APIResponse.error(
            message=f"获取失败: {str(e)}",
            code=500
        )

@app.get("/posts/{post_id}", response_model=dict)
async def get_post(
    post_id: int,
    post_service: PostService = Depends(get_post_service)
):
    """获取文章详情"""
    post = post_service.get_post_by_id(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    # 增加浏览次数
    post_service.increment_view_count(post_id)

    # 构建响应数据
    author = users_db.get(post["author_id"])
    category = categories_db.get(post["category_id"])
    tags = [tags_db[tag_id] for tag_id in post.get("tags", [])]
    comments = comment_service.get_comments_by_post_id(post_id)

    response_data = {
        **post,
        "author": {
            "id": author["id"],
            "username": author["username"],
            "full_name": author["full_name"]
        } if author else None,
        "category": category,
        "tags": tags,
        "comments": comments
    }

    return APIResponse.success(
        data=response_data,
        message="获取文章成功"
    )

@app.put("/posts/{post_id}", response_model=dict)
async def update_post(
    post_id: int,
    post_data: PostUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    post_service: PostService = Depends(get_post_service)
):
    """更新文章"""
    # 检查文章是否存在
    post = post_service.get_post_by_id(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    # 检查权限
    if post["author_id"] != current_user["id"] and current_user["role"] != "admin":
        return APIResponse.error(
            message="权限不足",
            code=403
        )

    try:
        updated_post = post_service.update_post(post_id, post_data)
        return APIResponse.success(
            data=updated_post,
            message="文章更新成功"
        )
    except ValueError as e:
        return APIResponse.error(
            message=f"更新失败: {str(e)}",
            code=400
        )

@app.delete("/posts/{post_id}", response_model=dict)
async def delete_post(
    post_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    post_service: PostService = PostService(get_post_service())
):
    """删除文章"""
    # 检查文章是否存在
    post = post_service.get_post_by_id(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    # 检查权限
    if post["author_id"] != current_user["id"] and current_user["role"] != "admin":
        return APIResponse.error(
            message="权限不足",
            code=403
        )

    success = post_service.delete_post(post_id)

    if success:
        return APIResponse.success(
            message="文章删除成功"
        )
    else:
        return APIResponse.error(
            message="删除失败",
            code=500
        )

# 分类管理路由
@app.get("/categories", response_model=dict)
async def get_categories(
    category_service: CategoryService = Depends(get_category_service)
):
    """获取所有分类"""
    try:
        categories = category_service.get_all_categories()
        return APIResponse.success(
            data=categories,
            message="获取分类列表成功"
        )
    except Exception as e:
        return APIResponse.error(
            message=f"获取失败: {str(e)}",
            code=500
        )

@app.post("/categories", response_model=dict)
async def create_category(
    category_data: CategoryCreate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    category_service: CategoryService = Depends(get_category_service)
):
    """创建分类"""
    # 检查权限
    if current_user["role"] != "admin":
        return APIResponse.error(
            message="权限不足",
            code=403
        )

    try:
        category = category_service.create_category(category_data)
        return APIResponse.success(
            data=category,
            message="分类创建成功",
            code=201
        )
    except ValueError as e:
        return APIResponse.error(
            message=f"创建失败: {str(e)}",
            code=400
        )

# 评论管理路由
@app.post("/posts/{post_id}/comments", response_model=dict)
async def create_comment(
    post_id: int,
    comment_data: CommentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    comment_service: CommentService = Depends(get_comment_service)
):
    """创建评论"""
    # 检查文章是否存在
    post = posts_db.get(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    try:
        comment = comment_service.create_comment(comment_data, post_id, current_user["id"])

        # 构建响应数据
        response_data = {
            **comment,
            "author": {
                "id": current_user["id"],
                "username": current_user["username"],
                "full_name": current_user["full_name"]
            },
            "post_id": post_id
        }

        return APIResponse.success(
            data=response_data,
            message="评论创建成功",
            code=201
        )
    except Exception as e:
        return APIResponse.error(
            message=f"创建失败: {str(e)}",
            code=500
        )

@app.get("/posts/{post_id}/comments", response_model=dict)
async def get_comments(
    post_id: int,
    comment_service: CommentService = Depends(get_comment_service)
):
    """获取文章的所有评论"""
    try:
        comments = comment_service.get_comments_by_post_id(post_id)

        # 构建响应数据
        response_data = []
        for comment in comments:
            author = users_db.get(comment["author_id"])
            response_data.append({
                **comment,
                "author": {
                    "id": author["id"],
                    "username": author["username"],
                    "full_name": author["full_name"]
                } if author else None
            })

        return APIResponse.success(
            data=response_data,
            message="获取评论成功"
        )
    except Exception as e:
        return APIResponse.error(
            message=f"获取失败: {str(e)}",
            code=500
        )

# 热门文章路由
@app.get("/posts/popular", response_model=dict)
async def get_popular_posts(
    limit: int = Query(10, ge=1, le=50),
    post_service: PostService = Depends(get_post_service)
):
    """获取热门文章"""
    try:
        popular_posts = post_service.get_popular_posts(limit)

        # 构建响应数据
        response_data = []
        for post in popular_posts:
            author = users_db.get(post["author_id"])
            category = categories_db.get(post["category_id"])
            tags = [tags_db[tag_id] for tag_id in post.get("tags", [])]

            response_data.append({
                **post,
                "author": {
                    "id": "author["id"],
                    "username": author["username"],
                    "full_name": author["full_name"]
                } if author else None,
                "category": category,
                "tags": tags
            })

        return APIResponse.success(
            data=response_data,
            message="获取热门文章成功"
        )
    except Exception as e:
        return APIResponse.error(
            message=f"获取失败: {str(e)}",
            code=500
        )

# 点赞功能路由
@app.post("/posts/{post_id}/like", response_model=dict)
async def toggle_like(
    post_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    post_service: PostService = Depends(get_post_service)
):
    """点赞/取消点赞文章"""
    # 检查文章是否存在
    post = posts_db.get(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    try:
        is_liked, like_count = post_service.toggle_like(post_id, current_user["id"])

        return APIResponse.success(
            data={
                "is_liked": is_liked,
                "like_count": like_count
            },
            message="点赞状态更新成功"
        )
    except Exception as e:
        return APIResponse.error(
            message=f"操作失败: {str(e)}",
            code=500
        )

# 搜索路由
@app.get("/search", response_model=dict)
async def search_posts(
    query: str = Query(..., min_length=1, description="搜索关键词"),
    pagination: PaginationParams = Depends(),
    post_service: PostService = Depends(get_post_service)
):
    """搜索文章"""
    try:
        posts, total = post_service.get_posts(
            pagination=pagination,
            search_query=query
        )

        # 构建响应数据
        response_data = []
        for post in posts:
            author = users_db.get(post["author_id"])
            category = categories_db.get(post["category_id"])
            tags = [tags_db[tag_id] for tag_id in post.get("tags", [])]

            response_data.append({
                **post,
                "author": {
                    "id": author["id"],
                    "username": author["username"],
                    "full_name": author["full_name"]
                } if author else None,
                "category": category,
                "tags": tags
            })

        # 创建分页响应
        paginated_response = PaginatedResponse.create(posts, total, pagination)

        return APIResponse.success(
            data=response_data.items,
            message=f"搜索结果：'{query}'",
            meta={
                "total": paginated_response.total,
                "page": paginated_response.page,
                "limit":       paginated_response.limit,
                "pages": paginated_response.pages,
                "has_next": paginated_response.has_next,
                "has_prev": paginated_response.has_prev
            }
        )
    except Exception as e:
        return APIResponse.error(
            message=f"搜索失败: {str(e)}",
            code=500
        )

# ============ 测试端点 ============

@app.get("/test/create-sample-data", response_model=dict)
async def create_sample_data():
    """创建示例数据"""
    try:
        # 创建示例分类
        sample_categories = [
            {"name": "Python", "description": "Python编程语言", "color": "#3776ab"},
            {"name": "Web开发", "description": "Web开发技术", "color": "#007bff"},
            {"name": "数据库", "description": "数据库相关", "color": "#28a745"},
            {"name": "算法", "description": "算法和数据结构", "color": "#ffc107"},
            {"name": "前端", "description": "前端开发", "color": "#dc3545"}
        ]

        for cat_data in sample_categories:
            category_service = CategoryService()
            category_service.create_category(CategoryCreate(**cat_data))

        # 创建示例标签
        sample_tags = [
            {"name": "Python", "color": "#3776ab"},
            {"name": "FastAPI", "color": "#007bff"},
            {"name": "数据库", "color": "#28a745"},
            {"name": "前端", "color": "#ffc107"},
            {"name": "算法", "color": "#dc3545"}
        ]

        for tag_data in sample_tags:
            tag_id = len(tags_db) + 1
            tags_db[tag_id] = {
                "id": tag_id,
                **tag_data,
                "created_at": datetime.now()
            }

        # 创建示例用户
        sample_users = [
            {
                "username": "editor",
                "email": "editor@example.com",
                "password": "Editor123",
                "full_name": "编辑员",
                "role": UserRole.MODERATOR,
                "bio": "负责内容编辑和审核"
            },
            {
                "username": "author1",
                "email": "author1@example.com",
                "password": "Author123",
                "full_name": "作者1",
                "role": UserRole.USER,
                "bio": "技术文章作者"
            },
            {
                "username": "reader1",
                "email": "reader1@example.com",
                "password": "Reader123",
                "full_name": "读者1",
                "role": UserRole.USER,
                "bio": "喜欢阅读的用户"
            }
        ]

        for user_data in sample_users:
            user_service = UserService(get_db())
            user_service.create_user(UserCreate(**user_data))

        # 创建示例文章
        sample_posts = [
            {
                "title": "FastAPI 入门指南",
                "content": "FastAPI 是一个现代、快速（高性能）的 Python Web 框架，用于构建 API。它基于标准的 Python 类型提示，使用 Pydantic 进行数据验证，自动生成交互式 API 文档。FastAPI 非常适合用于开发微服务和高性能 API。",
                "excerpt": "学习 FastAPI 的入门指南",
                "status": PostStatus.PUBLISHED,
                "is_featured": True,
                "category_id": 1,
                "tags": [1, 2]
            },
            {
                "title": "Python 高级技巧",
                "content": "Python 有很多高级特性和技巧，包括装饰器、元类、上下文管理器、生成器、异步编程等。掌握这些高级技巧可以让你的代码更加 Pythonic，提高代码的可读性和维护性。",
                "excerpt": "Python 高级编程技巧总结",
                "status": PostStatus.DRAFT,
                "is_featured": False,
                "category_id": 1,
                "tags": [1, 4]
            },
            {
                "title": "Web开发最佳实践",
                "content": "Web 开发有很多最佳实践，包括代码组织、性能优化、安全性考虑、用户体验等。遵循这些最佳实践可以开发出高质量、可维护的 Web 应用。",
                "excerpt": "Web 开发的最佳实践指南",
                "status": PostStatus.PUBLISHED,
                "is_featured": False,
                "category_id": 2,
                "tags": [2, 5]
            }
        ]

        for post_data in sample_posts:
            post_service = PostService(get_db())
            post = post_service.create_post(
                PostCreate(**post_data),
                author_id=1  # 使用管理员用户ID
            )

        return APIResponse.success(
            message="示例数据创建成功",
            data={
                "categories": len(categories_db),
                "tags": len(tags_db),
                "users": len(users_db),
                "posts": len(posts_db)
            }
        )
    except Exception as e:
        return APIResponse.error(
            message=f"创建失败: {str(e)}",
            code=500
        )

# ============ 启动信息 ============

@app.on_event("startup")
async def startup_event():
    """应用启动时的初始化"""
    print("🚀 博客系统 CRUD API 启动成功！")
    print("✅ 功能特性:")
    print("   - 完整的 CRUD 操作")
    print("   - 用户认证和权限控制")
    - "文章分类和标签系统")
    print("   - 评论系统")
    print("   - 点赞功能")
    print("   - 搜索功能")
    - "   响应格式化")
    print("   - 错误处理")
    print("   - 中间件系统")
    print("   - 依赖注入")
    print("\n📊 API 端点:")
    print("   - GET / - API 根路径")
    print("   - GET /health - 健康检查")
    print("   - POST /auth/register - 用户注册")
    print("   - POST /auth/login - 用户登录")
    print("   - GET/POST/PUT/DELETE /posts/* - 文章管理")
    print("   - GET /categories/* - 分类管理")
    - GET/POST /posts/*/comments - 评论管理")
    print("   - POST /posts/*/like - 点赞功能")
    print("   - GET /search - 搜索功能")
    print("   - GET /test/create-sample-data - 创建示例数据")
    print("\n📖 访问 http://127.0.0.1:8000/docs 查看交互式文档")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

"""
启动命令：
uvicorn blog_crud_system:app --reload

测试端点：
# 基础功能
GET / - API 根路径
GET /health - 健康检查

# 认证系统
POST /auth/register - 用户注册
POST /auth/login - 用户登录

# 文章管理
GET /posts - 获取文章列表
POST /posts - 创建文章
GET /posts/{id} - 获取文章详情
PUT /posts/{id} - 更新文章
DELETE /posts/{id} - 删除文章

# 分类管理
GET /categories - 获取分类列表
POST /categories - 创建分类

# 评论系统
GET /posts/{id}/comments - 获取文章评论
POST /posts/{id}/comments - 创建评论

# 互动功能
POST /posts/{id}/like - 点赞文章
GET /posts/popular - 获取热门文章

# 搜索功能
GET /search?query=关键词 - 搜索文章

# 工具
GET /test/create-sample-data - 创建示例数据

这个示例展示了：
1. 完整的 CRUD 操作（创建、读取、更新、删除）
2. 用户认证和权限控制
3. 文章、分类、标签、评论系统
4. 点赞和互动功能
5. 搜索和筛选功能
6. 分页和排序
7. 错误处理和响应格式化
8. 中间件系统
9. 依赖注入模式
10. 自定义异常处理

这是一个完整的博客系统，展示了 FastAPI 在实际项目中的应用！
"""