# 完整 CRUD API

## 📋 学习目标
- 综合运用前面所学的所有知识
- 构建一个功能完整的 CRUD API 系统
- 掌握 RESTful API 的最佳实践
- 学会 API 版本控制、文档生成等高级特性

## 🎯 前置知识
- 已完成 [数据库集成](02_数据库集成.md)
- 对 RESTful API 设计原则有深入理解
- 掌握前面所有的 FastAPI 知识

## 🏗️ 项目概述

我们将构建一个完整的博客系统 CRUD API，包含：

- **文章管理**：创建、读取、更新、删除文章
- **分类管理**：分类的 CRUD 操作
- **评论系统**：评论的完整生命周期管理
- **用户交互**：点赞、收藏、分享等功能
- **搜索和筛选**：多条件搜索和分页
- **API 版本控制**：支持多个 API 版本

## 🎨 项目架构

### 目录结构

```
blog_crud_api/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── post.py
│   │   ├── category.py
│   │   ├── comment.py
│   │   └── tag.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── post.py
│   │   ├── category.py
│   │   ├── comment.py
│   │   └── common.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── posts.py
│   │       ├── categories.py
│   │       ├── comments.py
│   │       └── search.py
│   │   └── v2/
│   │       ├── __init__.py
│   │       └── posts.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── post_service.py
│   │   ├── category_service.py
│   │   ├── comment_service.py
│   │   └── search_service.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── pagination.py
│   │   ├── filters.py
│   │   ├── responses.py
│   │   └── security.py
│   └── exceptions/
│       ├── __init__.py
│       ├── post.py
│       ├── validation.py
│       └── not_found.py
├── tests/
├── alembic/
├── requirements.txt
└── README.md
```

## 🔧 核心配置

### 分页工具

```python
from pydantic import BaseModel, Field
from typing import List, Optional, TypeVar, Generic
from math import ceil

T = TypeVar('T')

class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="页码")
    limit: int = Field(10, ge=1, le=100, description="每页数量")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit

class PaginatedResponse(BaseModel, Generic[T]):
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
```

### 响应格式化工具

```python
from fastapi import Response
from fastapi.responses import JSONResponse
from typing import Any, Optional
from datetime import datetime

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

    @staticmethod
    def paginated(
        paginated_data: PaginatedResponse,
        message: str = "获取成功"
    ):
        response_data = {
            "success": True,
            "message": message,
            "data": paginated_data.items,
            "pagination": {
                "total": paginated_data.total,
                "page": paginated_data.page,
                "limit": paginated_data.limit,
                "pages": paginated_data.pages,
                "has_next": paginated_data.has_next,
                "has_prev": paginated_data.has_prev
            },
            "timestamp": datetime.now().isoformat()
        }

        return JSONResponse(
            status_code=200,
            content=response_data
        )
```

## 📝 文章 CRUD 实现

### 数据模型

```python
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum

class PostStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"

class Post(BaseModel):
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
    reading_time = Column(Integer)

    # 外键
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)

    # 时间戳
    published_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 软删除
    deleted_at = Column(DateTime(timezone=True))
    is_deleted = Column(Boolean, default=False)

    # 关系
    author = relationship("User", back_populates="posts")
    category = relationship("Category", back_populates="posts")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary="post_tags", back_populates="posts")
    likes = relationship("PostLike", back_populates="post", cascade="all, delete-orphan")
```

### Pydantic 模型

```python
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class PostStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"

class PostBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=10)
    excerpt: Optional[str] = Field(None, max_length=500)
    status: PostStatus = PostStatus.DRAFT
    is_featured: bool = False
    category_id: int

class PostCreate(PostBase):
    tags: List[int] = []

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

    def calculate_reading_time(self) -> int:
        """计算阅读时间（假设每分钟200字）"""
        word_count = len(self.content.split())
        return max(1, ceil(word_count / 200))

class PostUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, min_length=10)
    excerpt: Optional[str] = Field(None, max_length=500)
    status: Optional[PostStatus] = None
    is_featured: Optional[bool] = None
    category_id: Optional[int] = None
    tags: Optional[List[int]] = None

class PostResponse(BaseModel):
    id: int
    title: str
    slug: str
    content: str
    excerpt: Optional[str]
    status: PostStatus
    is_featured: bool
    view_count: int
    like_count: int
    comment_count: int
    reading_time: int
    author_id: int
    category_id: int
    published_at: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]

    # 关联数据
    author: Optional["UserResponse"] = None
    category: Optional["CategoryResponse"] = None
    tags: List["TagResponse"] = []
    comments: List["CommentResponse"] = []

    class Config:
        from_attributes = True
```

### 服务层实现

```python
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import or_, and_, desc, func
from typing import List, Optional, Tuple
from datetime import datetime, timedelta

class PostService:
    def __init__(self, db: Session):
        self.db = db

    def create_post(self, post_data: PostCreate, author_id: int) -> Post:
        """创建文章"""
        # 生成唯一的 slug
        slug = self._generate_unique_slug(post_data.title)

        # 计算阅读时间
        reading_time = self._calculate_reading_time(post_data.content)

        db_post = Post(
            title=post_data.title,
            slug=slug,
            content=post_data.content,
            excerpt=post_data.excerpt,
            status=post_data.status,
            is_featured=post_data.is_featured,
            category_id=post_data.category_id,
            author_id=author_id,
            reading_time=reading_time,
            published_at=datetime.now() if post_data.status == PostStatus.PUBLISHED else None
        )

        self.db.add(db_post)
        self.db.flush()  # 获取ID

        # 添加标签关系
        if post_data.tags:
            for tag_id in post_data.tags:
                post_tag = PostTag(post_id=db_post.id, tag_id=tag_id)
                self.db.add(post_tag)

        self.db.commit()
        self.db.refresh(db_post)
        return db_post

    def get_post_by_id(self, post_id: int, include_relations: bool = False) -> Optional[Post]:
        """根据ID获取文章"""
        query = self.db.query(Post).filter(
            Post.id == post_id,
            Post.is_deleted == False
        )

        if include_relations:
            query = query.options(
                joinedload(Post.author),
                joinedload(Post.category),
                selectinload(Post.tags),
                selectinload(Post.comments)
            )

        return query.first()

    def get_posts(
        self,
        pagination: PaginationParams,
        status_filter: Optional[PostStatus] = None,
        category_id: Optional[int] = None,
        author_id: Optional[int] = None,
        featured_only: bool = False,
        search_query: Optional[str] = None
    ) -> Tuple[List[Post], int]:
        """获取文章列表"""
        query = self.db.query(Post).filter(Post.is_deleted == False)

        # 应用过滤条件
        if status_filter:
            query = query.filter(Post.status == status_filter)

        if category_id:
            query = query.filter(Post.category_id == category_id)

        if author_id:
            query = query.filter(Post.author_id == author_id)

        if featured_only:
            query = query.filter(Post.is_featured == True)

        if search_query:
            search_terms = search_query.split()
            search_filters = []
            for term in search_terms:
                search_filters.append(
                    or_(
                        Post.title.ilike(f"%{term}%"),
                        Post.content.ilike(f"%{term}%"),
                        Post.excerpt.ilike(f"%{term}%")
                    )
                )
            if search_filters:
                query = query.filter(and_(*search_filters))

        # 获取总数
        total = query.count()

        # 应用分页和排序
        posts = query.order_by(desc(Post.created_at)).offset(
            pagination.offset
        ).limit(pagination.limit).all()

        return posts, total

    def update_post(self, post_id: int, update_data: PostUpdate) -> Optional[Post]:
        """更新文章"""
        db_post = self.get_post_by_id(post_id)
        if not db_post:
            return None

        update_dict = update_data.dict(exclude_unset=True)

        # 更新字段
        for field, value in update_dict.items():
            setattr(db_post, field, value)

        # 如果有标签更新，重新设置标签关系
        if 'tags' in update_dict:
            # 删除现有标签关系
            self.db.query(PostTag).filter(PostTag.post_id == post_id).delete()

            # 添加新标签关系
            for tag_id in update_data['tags']:
                post_tag = PostTag(post_id=post_id, tag_id=tag_id)
                self.db.add(post_tag)

        # 如果状态改为发布，设置发布时间
        if 'status' in update_dict and update_data['status'] == PostStatus.PUBLISHED:
            db_post.published_at = datetime.now()

        self.db.commit()
        self.db.refresh(db_post)
        return db_post

    def delete_post(self, post_id: int, soft_delete: bool = True) -> bool:
        """删除文章"""
        db_post = self.get_post_by_id(post_id)
        if not db_post:
            return False

        if soft_delete:
            db_post.is_deleted = True
            db_post.deleted_at = datetime.now()
        else:
            self.db.delete(db_post)

        self.db.commit()
        return True

    def get_popular_posts(self, limit: int = 10, days: int = 30) -> List[Post]:
        """获取热门文章"""
        start_date = datetime.now() - timedelta(days=days)

        return self.db.query(Post).filter(
            and_(
                Post.is_deleted == False,
                Post.status == PostStatus.PUBLISHED,
                Post.published_at >= start_date
            )
        ).order_by(
            desc(Post.view_count),
            desc(Post.like_count),
            desc(Post.comment_count)
        ).limit(limit).all()

    def get_related_posts(self, post_id: int, limit: int = 5) -> List[Post]:
        """获取相关文章"""
        post = self.get_post_by_id(post_id)
        if not post:
            return []

        # 基于分类和标签获取相关文章
        query = self.db.query(Post).filter(
            and_(
                Post.id != post_id,
                Post.is_deleted == False,
                Post.status == PostStatus.PUBLISHED,
                or_(
                    Post.category_id == post.category_id,
                    Post.id.in_(
                        select(PostTag.tag_id).where(
                            PostTag.post_id == post_id
                        )
                    )
                )
            )
        ).order_by(desc(Post.published_at)).limit(limit)

        return query.all()

    def increment_view_count(self, post_id: int) -> bool:
        """增加浏览次数"""
        db_post = self.get_post_by_id(post_id)
        if not db_post:
            return False

        db_post.view_count += 1
        self.db.commit()
        return True

    def toggle_like(self, post_id: int, user_id: int) -> Tuple[bool, int]:
        """切换点赞状态"""
        # 检查是否已经点赞
        existing_like = self.db.query(PostLike).filter(
            PostLike.post_id == post_id,
            PostLike.user_id == user_id
        ).first()

        if existing_like:
            # 取消点赞
            self.db.delete(existing_like)
            # 减少点赞数
            self.db.query(Post).filter(Post.id == post_id).update({
                'like_count': Post.like_count - 1
            })
            is_liked = False
        else:
            # 添加点赞
            post_like = PostLike(post_id=post_id, user_id=user_id)
            self.db.add(post_like)
            # 增加点赞数
            self.db.query(Post).filter(Post.id == post_id).update({
                'like_count': Post.like_count + 1
            })
            is_liked = True

        self.db.commit()

        # 获取最新点赞数
        post = self.get_post_by_id(post_id)
        return is_liked, post.like_count if post else 0

    def get_posts_by_tag(self, tag_id: int, pagination: PaginationParams) -> Tuple[List[Post], int]:
        """根据标签获取文章"""
        query = self.db.query(Post).join(PostTag).filter(
            and_(
                PostTag.tag_id == tag_id,
                Post.is_deleted == False,
                Post.status == PostStatus.PUBLISHED
            )
        )

        total = query.count()
        posts = query.order_by(desc(Post.published_at)).offset(
            pagination.offset
        ).limit(pagination.limit).all()

        return posts, total

    # 私有辅助方法
    def _generate_unique_slug(self, title: str) -> str:
        """生成唯一的 slug"""
        import re
        import random

        # 清理标题
        slug = re.sub(r'[^\w\s-]', '', title)
        slug = re.sub(r'[-\s]+', '-', slug).strip('-')
        slug = slug.lower()

        # 检查唯一性
        original_slug = slug
        counter = 1

        while self.db.query(Post).filter(Post.slug == slug).first():
            slug = f"{original_slug}-{counter}"
            counter += 1

        return slug

    def _calculate_reading_time(self, content: str) -> int:
        """计算阅读时间（假设每分钟200字）"""
        word_count = len(content.split())
        return max(1, -(-word_count // 200))
```

### API 路由实现

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional

router = APIRouter(prefix="/posts", tags=["文章"])

@router.post("/", response_model=dict)
async def create_post(
    post_data: PostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建文章"""
    try:
        post = post_service.create_post(post_data, current_user.id)
        return APIResponse.success(
            data=PostResponse.from_orm(post),
            message="文章创建成功",
            code=201
        )
    except ValueError as e:
        return APIResponse.error(
            message=f"创建失败: {str(e)}",
            code=400
        )

@router.get("/", response_model=dict)
async def get_posts(
    pagination: PaginationParams = Depends(),
    status: Optional[PostStatus] = None,
    category_id: Optional[int] = Query(None),
    featured_only: bool = Query(False),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """获取文章列表"""
    try:
        posts, total = post_service.get_posts(
            pagination=pagination,
            status_filter=status,
            category_id=category_id,
            featured_only=featured_only,
            search_query=search
        )

        paginated_response = PaginatedResponse.create(posts, total, pagination)

        return APIResponse.paginated(
            paginated_data=paginated_response,
            message="获取文章列表成功"
        )
    except Exception as e:
        return APIResponse.error(
            message=f"获取失败: {str(e)}",
            code=500
        )

@router.get("/{post_id}", response_model=dict)
async def get_post(
    post_id: int,
    include_relations: bool = Query(False),
    db: Session = Depends(get_db)
):
    """获取文章详情"""
    post = post_service.get_post_by_id(post_id, include_relations=include_relations)

    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    # 增加浏览次数
    post_service.increment_view_count(post_id)

    return APIResponse.success(
        data=PostResponse.from_orm(post),
        message="获取文章成功"
    )

@router.put("/{post_id}", response_model=dict)
async def update_post(
    post_id: int,
    post_data: PostUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新文章"""
    # 检查权限
    post = post_service.get_post_by_id(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    if post.author_id != current_user.id and current_user.role != "admin":
        return APIResponse.error(
            message="权限不足",
            code=403
        )

    try:
        updated_post = post_service.update_post(post_id, post_data)
        return APIResponse.success(
            data=PostResponse.from_orm(updated_post),
            message="文章更新成功"
        )
    except ValueError as e:
        return APIResponse.error(
            message=f"更新失败: {str(e)}",
            code=400
        )

@router.delete("/{post_id}", response_model=dict)
async def delete_post(
    post_id: int,
    soft_delete: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除文章"""
    # 检查权限
    post = post_service.get_post_by_id(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    if post.author_id != current_user.id and current_user.role != "admin":
        return APIResponse.error(
            message="权限不足",
            code=403
        )

    success = post_service.delete_post(post_id, soft_delete=soft_delete)

    if success:
        return APIResponse.success(
            message="文章删除成功"
        )
    else:
        return APIResponse.error(
            message="删除失败",
            code=500
        )

@router.post("/{post_id}/like", response_model=dict)
async def toggle_like_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """点赞/取消点赞文章"""
    # 检查文章是否存在
    post = post_service.get_post_by_id(post_id)
    if not post:
        return APIResponse.error(
            message="文章不存在",
            code=404
        )

    try:
        is_liked, like_count = post_service.toggle_like(post_id, current_user.id)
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

@router.get("/{post_id}/related", response_model=dict)
async def get_related_posts(
    post_id: int,
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db)
):
    """获取相关文章"""
    related_posts = post_service.get_related_posts(post_id, limit)

    return APIResponse.success(
        data=[PostResponse.from_orm(post) for post in related_posts],
        message="获取相关文章成功"
    )

@router.get("/popular", response_model=dict)
async def get_popular_posts(
    limit: int = Query(10, ge=1, le=50),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """获取热门文章"""
    try:
        popular_posts = post_service.get_popular_posts(limit, days)
        return APIResponse.success(
            data=[PostResponse.from_orm(post) for post in popular_posts],
            message="获取热门文章成功"
        )
    except Exception as e:
        return APIResponse.error(
            message=f"获取失败: {str(e)}",
            code=500
        )
```

## 🎯 API 版本控制

### 版本管理中间件

```python
from fastapi import APIRouter, Request
from typing import Optional

class APIVersionMiddleware:
    def __init__(self, app, default_version: str = "v1"):
        self.app = app
        self.default_version = default_version

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # 从URL路径中提取版本
        path = scope["path"]
        version = self._extract_version(path) or self.default_version

        # 更新路径以包含版本
        scope["path"] = f"/{version}{path}"
        scope["api_version"] = version

        await self.app(scope, receive, send)

    def _extract_version(self, path: str) -> Optional[str]:
        """从路径中提取版本号"""
        if path.startswith("/v1/"):
            return "v1"
        elif path.startswith("/v2/"):
            return "v2"
        return None

# 在 FastAPI 应用中使用
app = FastAPI()
app.add_middleware(APIVersionMiddleware)

# 创建版本化路由
v1_router = APIRouter(prefix="/v1/posts", tags=["文章 v1"])
v2_router = APIRouter(prefix="/v2/posts", tags=["文章 v2"])

@v1_router.get("/")
async def get_posts_v1():
    return {"message": "V1 API", "version": "1.0"}

@v2_router.get("/")
async def get_posts_v2():
    return {"message": "V2 API", "version": "2.0", "features": ["enhanced_search", "analytics"]}

app.include_router(v1_router)
app.include_router(v2_router)
```

## 🧪 测试用例

### CRUD 操作测试

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import json

class TestPostAPI:
    def test_create_post(self, client: TestClient, db_session: Session, test_user):
        """测试创建文章"""
        post_data = {
            "title": "测试文章",
            "content": "这是一篇测试文章的内容，需要至少10个字符。",
            "excerpt": "测试摘要",
            "status": "published",
            "is_featured": False,
            "category_id": 1,
            "tags": [1, 2]
        }

        headers = {"Authorization": f"Bearer {test_user.token}"}
        response = client.post("/posts/", json=post_data, headers=headers)

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == "测试文章"
        assert data["data"]["slug"] is not None

    def test_get_posts(self, client: TestClient):
        """测试获取文章列表"""
        response = client.get("/posts/")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "pagination" in data
        assert isinstance(data["data"], list)

    def test_get_post(self, client: TestClient, test_post):
        """测试获取单个文章"""
        response = client.get(f"/posts/{test_post.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == test_post.id

    def test_update_post(self, client: TestClient, test_post, test_user):
        """测试更新文章"""
        update_data = {
            "title": "更新后的标题",
            "content": "更新后的内容，需要至少10个字符。"
        }

        headers = {"Authorization": f"Bearer {test_user.token}"}
        response = client.put(f"/posts/{test_post.id}", json=update_data, headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == "更新后的标题"

    def test_delete_post(self, client: TestClient, test_post, test_user):
        """测试删除文章"""
        headers = {"Authorization": f"Bearer {test_user.token}"}
        response = client.delete(f"/posts/{test_post.id}", headers=headers)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_like_post(self, client: TestClient, test_post, test_user):
        """测试点赞功能"""
        headers = {"Authorization": f"Bearer {test_user.token}"}

        # 第一次点赞
        response = client.post(f"/posts/{test_post.id}/like", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["is_liked"] is True
        assert data["data"]["like_count"] > 0

        # 第二次取消点赞
        response = client.post(f"/posts/{test_post.id}/like", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["is_liked"] is False

    def test_search_posts(self, client: TestClient):
        """测试搜索功能"""
        response = client.get("/posts/?search=测试")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert isinstance(data["data"], list)

    def test_popular_posts(self, client: TestClient):
        """测试热门文章"""
        response = client.get("/posts/popular?limit=5&days=7")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert isinstance(data["data"], list)
        assert len(data["data"]) <= 5

    def test_related_posts(self, client: TestClient, test_post):
        """测试相关文章"""
        response = client.get(f"/posts/{test_post.id}/related")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert isinstance(data["data"], list)

    def test_unauthorized_access(self, client: TestClient, test_post):
        """测试未授权访问"""
        # 未登录用户尝试更新文章
        update_data = {"title": "未授权更新"}
        response = client.put(f"/posts/{test_post.id}", json=update_data)
        assert response.status_code == 401

        # 未登录用户尝试删除文章
        response = client.delete(f"/posts/{test_post.id}")
        assert response.status_code == 401

    def test_nonexistent_post(self, client: TestClient, test_user):
        """测试操作不存在的文章"""
        non_existent_id = 99999
        headers = {"Authorization": f"Bearer {test_user.token}"}

        response = client.get(f"/posts/{non_existent_id}", headers=headers)
        assert response.status_code == 404

        response = client.put(f"/posts/{non_existent_id}", json={}, headers=headers)
        assert response.status_code == 404

        response = client.delete(f"/posts/{non_existent_id}", headers=headers)
        assert response.status_code == 404
```

## ✅ 练习

### 练习 1：实现高级搜索功能
```python
# 实现以下功能：
# - 全文搜索
# - 高级筛选（日期范围、标签组合）
# - 搜索建议
# - 搜索历史记录
# - 搜索统计
```

### 练习 2：增强评论系统
```python
# 实现以下功能：
# - 嵌套评论
# - 评论审核
# - 评论点赞
# - 评论举报
# - 评论通知
```

### 练习 3：实现缓存机制
```python
# 实现以下功能：
# - Redis 缓存热门文章
# - 缓存用户偏好
# - 缓存搜索结果
# - 缓存失效策略
# - 缓存监控
```

## 🔍 常见问题

### Q: 如何处理大文本内容？
A: 考虑使用专门的文本存储服务（如 AWS S3），在数据库中只存储引用。

### Q: 如何处理并发更新？
A: 使用数据库锁机制（如 SELECT FOR UPDATE）或乐观锁（版本号控制）。

### Q: 如何实现软删除和真实删除？
A: 添加 `is_deleted` 标记和 `deleted_at` 字段，定期清理软删除的数据。

### Q: 如何优化大量数据的查询性能？
A：使用索引、分页、缓存、数据库分区和读写分离等策略。

### Q: 如何处理API版本升级？
A: 使用版本控制中间件，保持向后兼容，逐步废弃旧版本。

## 🎉 总结

通过这个完整的 CRUD API 项目，你已经掌握了：

- ✅ **完整的 CRUD 操作实现**
- ✅ **RESTful API 设计最佳实践**
- ✅ **分页、搜索、筛选功能**
- ✅ **API 版本控制**
- ✅ **权限控制和认证**
- ✅ **响应格式化**
- ✅ **错误处理和测试**

## 🎯 实战项目学习完成！

恭喜你！现在你已经完成了 FastAPI 实战项目的学习，包括：
- ✅ 用户管理系统
- ✅ 数据库集成
- ✅ 完整的 CRUD API

你已经具备了构建专业级 FastAPI 应用的能力，可以开始开发真实的项目了！

---

**💡 小贴士：完整的 CRUD API 是 Web 应用的核心。记住要关注用户体验、性能优化、安全性和可维护性。好的 API 设计应该直观、一致、有良好的文档和错误处理。继续学习和实践，你将成为一名出色的 FastAPI 开发者！**