"""
FastAPI GET 和 POST 请求综合示例
这个文件展示了 GET 和 POST 请求的各种用法
"""

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict
from datetime import datetime
import uuid

app = FastAPI(
    title="用户管理系统 API",
    description="一个简单的用户管理系统，演示 GET 和 POST 请求",
    version="1.0.0"
)

# 模拟数据库
users_db = {}
posts_db = {}
comments_db = {}

# Pydantic 模型定义
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: EmailStr
    full_name: Optional[str] = None
    age: int = Field(..., ge=13, le=120)

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)

class UserResponse(UserBase):
    id: int
    created_at: datetime
    is_active: bool = True

    class Config:
        orm_mode = True

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    age: Optional[int] = Field(None, ge=13, le=120)

class PostBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=10)
    summary: Optional[str] = None
    tags: List[str] = []

class PostCreate(PostBase):
    author_id: int
    is_published: bool = False

class PostResponse(PostBase):
    id: int
    author_id: int
    created_at: datetime
    updated_at: datetime
    views: int = 0

class CommentBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=500)
    author_name: str = Field(..., min_length=1, max_length=50)

class CommentCreate(CommentBase):
    post_id: int

class CommentResponse(CommentBase):
    id: int
    post_id: int
    created_at: datetime

# ============ GET 请求示例 ============

@app.get("/", response_model=Dict[str, str])
async def root():
    """API 根路径"""
    return {
        "message": "欢迎使用用户管理系统 API",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "健康",
        "timestamp": datetime.now().isoformat(),
        "user_count": len(users_db),
        "post_count": len(posts_db)
    }

@app.get("/users", response_model=List[UserResponse])
async def get_all_users():
    """获取所有用户"""
    return list(users_db.values())

@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int):
    """获取指定用户"""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户未找到")
    return users_db[user_id]

@app.get("/users/{user_id}/posts", response_model=List[PostResponse])
async def get_user_posts(user_id: int, published_only: bool = False):
    """获取用户的所有文章"""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户未找到")

    user_posts = [
        post for post in posts_db.values()
        if post["author_id"] == user_id
        and (not published_only or post["is_published"])
    ]

    return user_posts

@app.get("/posts", response_model=List[PostResponse])
async def get_all_posts(
    skip: int = 0,
    limit: int = 10,
    tag: Optional[str] = None,
    author_id: Optional[int] = None
):
    """获取所有文章，支持分页和筛选"""
    posts = list(posts_db.values())

    # 筛选
    if tag:
        posts = [p for p in posts if tag in p["tags"]]
    if author_id:
        posts = [p for p in posts if p["author_id"] == author_id]

    # 分页
    return posts[skip:skip + limit]

@app.get("/posts/{post_id}", response_model=PostResponse)
async def get_post(post_id: int):
    """获取指定文章"""
    if post_id not in posts_db:
        raise HTTPException(status_code=404, detail="文章未找到")

    # 增加浏览次数
    posts_db[post_id]["views"] += 1
    return posts_db[post_id]

@app.get("/posts/{post_id}/comments", response_model=List[CommentResponse])
async def get_post_comments(post_id: int):
    """获取文章的所有评论"""
    if post_id not in posts_db:
        raise HTTPException(status_code=404, detail="文章未找到")

    comments = [
        comment for comment in comments_db.values()
        if comment["post_id"] == post_id
    ]

    return comments

@app.get("/stats", response_model=Dict)
async def get_stats():
    """获取系统统计信息"""
    total_users = len(users_db)
    total_posts = len(posts_db)
    total_comments = len(comments_db)

    # 统计活跃用户（有发文章的用户）
    active_users = len(set(post["author_id"] for post in posts_db.values()))

    # 统计发布状态
    published_posts = sum(1 for post in posts_db.values() if post["is_published"])
    draft_posts = total_posts - published_posts

    return {
        "用户统计": {
            "总用户数": total_users,
            "活跃用户数": active_users
        },
        "文章统计": {
            "总文章数": total_posts,
            "已发布": published_posts,
            "草稿": draft_posts
        },
        "评论统计": {
            "总评论数": total_comments,
            "平均每篇文章评论数": total_comments / total_posts if total_posts > 0 else 0
        }
    }

# ============ POST 请求示例 ============

@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate):
    """创建新用户"""
    # 检查用户名是否已存在
    for existing_user in users_db.values():
        if existing_user["username"] == user.username:
            raise HTTPException(
                status_code=409,
                detail="用户名已存在"
            )
        if existing_user["email"] == user.email:
            raise HTTPException(
                status_code=409,
                detail="邮箱已被使用"
            )

    # 创建新用户
    user_id = len(users_db) + 1
    new_user = {
        "id": user_id,
        **user.dict(),
        "created_at": datetime.now(),
        "is_active": True
    }

    # 在实际应用中，这里应该加密密码
    # 为了示例，我们简单地存储密码（注意：这不是安全的做法！）

    users_db[user_id] = new_user
    return new_user

@app.post("/users/{user_id}/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(user_id: int, post: PostCreate):
    """为用户创建新文章"""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户未找到")

    post_id = len(posts_db) + 1
    now = datetime.now()

    new_post = {
        "id": post_id,
        **post.dict(),
        "created_at": now,
        "updated_at": now,
        "views": 0
    }

    posts_db[post_id] = new_post
    return new_post

@app.post("/posts/{post_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(post_id: int, comment: CommentCreate):
    """为文章添加评论"""
    if post_id not in posts_db:
        raise HTTPException(status_code=404, detail="文章未找到")

    comment_id = len(comments_db) + 1
    new_comment = {
        "id": comment_id,
        "post_id": post_id,
        **comment.dict(),
        "created_at": datetime.now()
    }

    comments_db[comment_id] = new_comment
    return new_comment

@app.post("/login")
async def login(username: str, password: str):
    """用户登录"""
    # 查找用户
    user = None
    for u in users_db.values():
        if u["username"] == username:
            user = u
            break

    if not user or user["password"] != password:
        raise HTTPException(
            status_code=401,
            detail="用户名或密码错误"
        )

    # 在实际应用中，这里应该生成 JWT token
    return {
        "message": "登录成功",
        "user_id": user["id"],
        "username": user["username"],
        "access_token": "fake_token_here",
        "token_type": "bearer"
    }

# ============ 混合 GET/POST 示例 ============

@app.post("/users/{user_id}/follow", status_code=status.HTTP_200_OK)
async def follow_user(user_id: int, current_user_id: int):
    """关注用户"""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="要关注的用户未找到")

    if current_user_id not in users_db:
        raise HTTPException(status_code=404, detail="当前用户未找到")

    if user_id == current_user_id:
        raise HTTPException(status_code=400, detail="不能关注自己")

    return {
        "message": f"用户 {current_user_id} 已关注用户 {user_id}",
        "followed_at": datetime.now()
    }

@app.post("/posts/{post_id}/like", status_code=status.HTTP_200_OK)
async def like_post(post_id: int, user_id: int):
    """点赞文章"""
    if post_id not in posts_db:
        raise HTTPException(status_code=404, detail="文章未找到")

    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="用户未找到")

    # 在实际应用中，这里应该检查是否已经点赞过
    return {
        "message": f"用户 {user_id} 已点赞文章 {post_id}",
        "liked_at": datetime.now(),
        "total_likes": 42  # 模拟总点赞数
    }

# ============ 初始化一些示例数据 ============

@app.on_event("startup")
async def startup_event():
    """应用启动时创建一些示例数据"""

    # 创建示例用户
    users = [
        UserCreate(
            username="zhangsan",
            email="zhangsan@example.com",
            password="123456",
            full_name="张三",
            age=25
        ),
        UserCreate(
            username="lisi",
            email="lisi@example.com",
            password="123456",
            full_name="李四",
            age=30
        ),
        UserCreate(
            username="wangwu",
            email="wangwu@example.com",
            password="123456",
            full_name="王五",
            age=28
        )
    ]

    for user in users:
        user_id = len(users_db) + 1
        users_db[user_id] = {
            "id": user_id,
            **user.dict(),
            "created_at": datetime.now(),
            "is_active": True
        }

    # 创建示例文章
    posts = [
        PostCreate(
            title="Python 学习心得",
            content="我在学习 Python 过程中的一些心得体会...",
            summary="Python 初学者指南",
            tags=["Python", "编程", "学习"],
            author_id=1,
            is_published=True
        ),
        PostCreate(
            title="FastAPI 入门教程",
            content="FastAPI 是一个现代化的 Web 框架...",
            summary="学习 FastAPI 的第一步",
            tags=["FastAPI", "Web", "API"],
            author_id=2,
            is_published=True
        ),
        PostCreate(
            title="数据结构与算法",
            content="这是我的算法学习笔记...",
            summary="算法学习心得",
            tags=["算法", "数据结构"],
            author_id=1,
            is_published=False
        )
    ]

    for post in posts:
        post_id = len(posts_db) + 1
        now = datetime.now()
        posts_db[post_id] = {
            "id": post_id,
            **post.dict(),
            "created_at": now,
            "updated_at": now,
            "views": 0
        }

    print("示例数据已创建完成！")
    print(f"创建了 {len(users_db)} 个用户")
    print(f"创建了 {len(posts_db)} 篇文章")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

"""
启动命令：
uvicorn get_post_examples:app --reload

测试地址：
API 文档：http://127.0.0.1:8000/docs
健康检查：http://127.0.0.1:8000/health
系统统计：http://127.0.0.1:8000/stats

这个示例展示了：
1. GET 请求的各种用法（列表、详情、筛选、分页）
2. POST 请求的各种用法（创建资源、表单提交）
3. Pydantic 模型的使用和验证
4. 错误处理和状态码
5. 实际的业务逻辑（用户、文章、评论系统）
"""