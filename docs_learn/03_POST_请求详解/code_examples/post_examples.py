"""
FastAPI POST 请求综合示例
展示各种 POST 请求用法，包括请求体处理、Pydantic 模型、表单数据、文件上传等
"""

from fastapi import FastAPI, File, Form, UploadFile, HTTPException, status
from pydantic import BaseModel, Field, validator, EmailStr
from typing import List, Optional, Dict, Union
from datetime import datetime, date
from decimal import Decimal
import uuid
import os
import aiofiles
import re

app = FastAPI(
    title="POST 请求示例 API",
    description="演示 FastAPI 中 POST 请求的各种用法",
    version="1.0.0"
)

# 配置
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ============ 简单 POST 请求示例 ============

class SimpleMessage(BaseModel):
    message: str
    timestamp: Optional[datetime] = None

@app.post("/echo")
async def echo_message(msg: SimpleMessage):
    """
    简单的回显接口
    """
    return {
        "received": msg.message,
        "echo": f"你说: {msg.message}",
        "timestamp": msg.timestamp or datetime.now()
    }

@app.post("/contact")
async def contact_form(
    name: str = Form(..., min_length=1, max_length=50),
    email: str = Form(..., regex=r'^[^@]+@[^@]+\.[^@]+$'),
    message: str = Form(..., min_length=10)
):
    """
    联系表单 - 简单表单数据处理
    """
    return {
        "message": "联系表单已提交",
        "contact": {
            "name": name,
            "email": email,
            "message": message
        },
        "submitted_at": datetime.now()
    }

# ============ Pydantic 模型示例 ============

class UserRegistration(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(..., min_length=6)
    confirm_password: str
    full_name: Optional[str] = None
    age: int = Field(..., ge=13, le=120)
    phone: Optional[str] = Field(None, regex=r'^1[3-9]\d{9}$')
    bio: Optional[str] = Field(None, max_length=500)
    preferences: Dict[str, Union[str, int, bool]] = {}
    agree_terms: bool = True

    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'password' in values and v != values['password']:
            raise ValueError('密码确认不匹配')
        return v

    @validator('username')
    def username_format(cls, v):
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('用户名只能包含字母、数字和下划线')
        return v.lower()

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('密码至少8位')
        if not re.search(r'[A-Z]', v):
            raise ValueError('密码必须包含大写字母')
        if not re.search(r'[a-z]', v):
            raise ValueError('密码必须包含小写字母')
        if not re.search(r'\d', v):
            raise ValueError('密码必须包含数字')
        return v

    @validator('agree_terms')
    def must_agree_terms(cls, v):
        if not v:
            raise ValueError('必须同意服务条款')
        return v

@app.post("/auth/register", status_code=201)
async def register_user(user_data: UserRegistration):
    """
    用户注册 - 复杂 Pydantic 模型验证
    """
    # 模拟数据库检查
    existing_users = ["admin", "test", "user"]
    if user_data.username in existing_users:
        raise HTTPException(
            status_code=409,
            detail="用户名已存在"
        )

    # 生成用户ID
    user_id = f"USR{int(datetime.now().timestamp())}"

    return {
        "message": "注册成功",
        "user": {
            "id": user_id,
            "username": user_data.username,
            "email": user_data.email,
            "full_name": user_data.full_name,
            "age": user_data.age,
            "registered_at": datetime.now()
        },
        "next_steps": [
            "检查邮箱验证邮件",
            "完善个人资料",
            "开始使用系统"
        ]
    }

# ============ 嵌套模型示例 ============

class Address(BaseModel):
    street: str = Field(..., min_length=5)
    city: str
    state: Optional[str] = None
    country: str = Field(..., min_length=2)
    postal_code: str = Field(..., regex=r'^\d{5,10}$')
    is_primary: bool = False

class ContactInfo(BaseModel):
    email: EmailStr
    phone: Optional[str] = Field(None, regex=r'^1[3-9]\d{9}$')
    address: Optional[Address] = None

class UserProfile(BaseModel):
    user_id: Optional[int] = None
    username: str
    contact_info: ContactInfo
    bio: Optional[str] = Field(None, max_length=1000)
    interests: List[str] = Field(default=[], max_items=20)
    social_links: Dict[str, str] = {}
    privacy_settings: Dict[str, bool] = {}

    @validator('interests')
    def unique_interests(cls, v):
        return list(set(interest.lower() for interest in v))

    @validator('social_links')
    def validate_social_links(cls, v):
        allowed_platforms = ['twitter', 'linkedin', 'github', 'website']
        for platform in v:
            if platform not in allowed_platforms:
                raise ValueError(f'不支持的社交平台: {platform}')
        return v

@app.post("/users/profile")
async def create_user_profile(profile: UserProfile):
    """
    创建用户资料 - 嵌套模型示例
    """
    # 生成资料ID
    profile_id = f"PROF{uuid.uuid4().hex[:8]}"

    return {
        "message": "用户资料创建成功",
        "profile_id": profile_id,
        "username": profile.username,
        "email": profile.contact_info.email,
        "city": profile.contact_info.address.city if profile.contact_info.address else None,
        "interests_count": len(profile.interests),
        "created_at": datetime.now()
    }

# ============ 产品和订单模型示例 ============

class ProductVariant(BaseModel):
    sku: str = Field(..., min_length=1)
    name: str
    price: Decimal = Field(..., gt=0)
    compare_price: Optional[Decimal] = Field(None, gt=0)
    inventory: int = Field(..., ge=0)
    weight: Optional[Decimal] = Field(None, gt=0)
    attributes: Dict[str, str] = {}

class ProductCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=10, max_length=2000)
    handle: str = Field(..., regex=r'^[a-z0-9-]+$')
    category: str
    tags: List[str] = Field(default=[], max_items=10)
    variants: List[ProductVariant] = Field(..., min_items=1)
    seo_title: Optional[str] = Field(None, max_length=60)
    seo_description: Optional[str] = Field(None, max_length=160)
    status: str = Field("draft", regex=r"^(draft|active|archived)$")

    @validator('handle')
    def handle_format(cls, v):
        if not re.match(r'^[a-z0-9-]+$', v):
            raise ValueError('句柄只能包含小写字母、数字和连字符')
        return v.lower()

    @validator('variants')
    def unique_skus(cls, v):
        skus = [variant.sku for variant in v]
        if len(skus) != len(set(skus)):
            raise ValueError('SKU 必须唯一')
        return v

@app.post("/products")
async def create_product(product: ProductCreate):
    """
    创建产品 - 复杂业务模型
    """
    # 模拟产品ID生成
    product_id = len(products) + 1

    # 计算价格范围
    prices = [float(variant.price) for variant in product.variants]
    price_range = {
        "min": min(prices),
        "max": max(prices)
    }

    return {
        "message": "产品创建成功",
        "product": {
            "id": product_id,
            "title": product.title,
            "handle": product.handle,
            "category": product.category,
            "status": product.status,
            "variants_count": len(product.variants),
            "price_range": price_range,
            "tags": product.tags
        },
        "created_at": datetime.now()
    }

# ============ 文件上传示例 ============

@app.post("/upload/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    user_id: int = Form(...),
    description: str = Form("", max_length=200)
):
    """
    上传用户头像
    """
    # 验证文件类型
    allowed_types = ["image/jpeg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="只支持 JPG、PNG、GIF、WebP 格式的图片"
        )

    # 验证文件大小 (5MB)
    max_size = 5 * 1024 * 1024
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail="文件大小不能超过 5MB"
        )

    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_extension = file.filename.split(".")[-1] if file.filename else "jpg"
    safe_filename = f"avatar_{user_id}_{timestamp}.{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    # 保存文件
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(content)

    return {
        "message": "头像上传成功",
        "user_id": user_id,
        "file_info": {
            "original_name": file.filename,
            "saved_name": safe_filename,
            "size": len(content),
            "type": file.content_type,
            "description": description
        },
        "uploaded_at": datetime.now()
    }

@app.post("/upload/documents")
async def upload_documents(
    files: List[UploadFile] = File(...),
    category: str = Form(..., regex=r"^(contract|invoice|report|other)$"),
    description: str = Form("", max_length=500)
):
    """
    批量上传文档
    """
    if len(files) > 10:
        raise HTTPException(
            status_code=400,
            detail="一次最多上传10个文件"
        )

    uploaded_files = []
    errors = []

    allowed_types = [
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
        "image/jpeg",
        "image/png"
    ]

    for i, file in enumerate(files):
        try:
            # 验证文件类型
            if file.content_type not in allowed_types:
                errors.append(f"{file.filename}: 不支持的文件类型")
                continue

            # 验证文件大小 (10MB)
            file_content = await file.read()
            max_size = 10 * 1024 * 1024
            if len(file_content) > max_size:
                errors.append(f"{file.filename}: 文件太大")
                continue

            # 保存文件
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_filename = f"{category}_{timestamp}_{file.filename}"
            file_path = os.path.join(UPLOAD_DIR, safe_filename)

            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(file_content)

            uploaded_files.append({
                "original_name": file.filename,
                "saved_name": safe_filename,
                "size": len(file_content),
                "type": file.content_type
            })

        except Exception as e:
            errors.append(f"{file.filename}: 处理失败 - {str(e)}")

    return {
        "message": "文档上传完成",
        "category": category,
        "description": description,
        "uploaded_count": len(uploaded_files),
        "error_count": len(errors),
        "uploaded_files": uploaded_files,
        "errors": errors
    }

# ============ 批量操作示例 ============

class BulkOperation(BaseModel):
    operation: str = Field(..., regex=r"^(create|update|delete)$")
    items: List[Dict] = Field(..., min_items=1, max_items=100)
    options: Dict[str, Union[str, int, bool]] = {}

    @validator('items')
    def items_not_empty(cls, v):
        if not v:
            raise ValueError('操作项目不能为空')
        return v

@app.post("/bulk/users")
async def bulk_user_operation(bulk_op: BulkOperation):
    """
    批量用户操作
    """
    results = []
    errors = []

    for i, item in enumerate(bulk_op.items):
        try:
            if bulk_op.operation == "create":
                # 模拟用户创建
                result = {
                    "index": i,
                    "action": "created",
                    "user_id": f"USR{int(datetime.now().timestamp()) + i}",
                    "username": item.get("username", "unknown")
                }
                results.append(result)

            elif bulk_op.operation == "update":
                # 模拟用户更新
                result = {
                    "index": i,
                    "action": "updated",
                    "user_id": item.get("user_id"),
                    "updated_fields": list(item.keys())
                }
                results.append(result)

            elif bulk_op.operation == "delete":
                # 模拟用户删除
                result = {
                    "index": i,
                    "action": "deleted",
                    "user_id": item.get("user_id")
                }
                results.append(result)

        except Exception as e:
            errors.append({
                "index": i,
                "item": item,
                "error": str(e)
            })

    return {
        "message": f"批量{bulk_op.operation}操作完成",
        "operation": bulk_op.operation,
        "total_items": len(bulk_op.items),
        "success_count": len(results),
        "error_count": len(errors),
        "results": results,
        "errors": errors,
        "processed_at": datetime.now()
    }

# ============ 复杂表单示例 ============

@app.post("/event-registration")
async def register_event(
    # 基本信息
    name: str = Form(..., min_length=1, max_length=50),
    email: str = Form(..., regex=r'^[^@]+@[^@]+\.[^@]+$'),
    phone: str = Form(..., regex=r'^1[3-9]\d{9}$'),

    # 活动信息
    event_type: str = Form(..., regex=r"^(conference|workshop|seminar)$"),
    participant_count: int = Form(..., ge=1, le=10),
    special_requirements: str = Form("", max_length=500),

    # 文件上传
    id_card: UploadFile = File(...),
    company_logo: Optional[UploadFile] = File(None),
    supporting_docs: List[UploadFile] = File([]),

    # 同意条款
    agree_terms: bool = Form(...),
    subscribe_newsletter: bool = Form(False)
):
    """
    活动注册 - 复杂多部分表单
    """
    if not agree_terms:
        raise HTTPException(
            status_code=400,
            detail="必须同意活动条款才能注册"
        )

    # 验证身份证件
    if id_card.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="身份证件必须是 JPG 或 PNG 格式"
        )

    # 保存文件
    saved_files = {}
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 保存身份证
    id_filename = f"idcard_{timestamp}_{id_card.filename}"
    id_path = os.path.join(UPLOAD_DIR, id_filename)
    id_content = await id_card.read()
    async with aiofiles.open(id_path, 'wb') as f:
        await f.write(id_content)
    saved_files["id_card"] = id_filename

    # 保存公司 logo
    if company_logo:
        logo_filename = f"logo_{timestamp}_{company_logo.filename}"
        logo_path = os.path.join(UPLOAD_DIR, logo_filename)
        logo_content = await company_logo.read()
        async with aiofiles.open(logo_path, 'wb') as f:
            await f.write(logo_content)
        saved_files["company_logo"] = logo_filename

    # 保存支持文档
    supporting_files = []
    for i, doc in enumerate(supporting_docs):
        doc_filename = f"doc_{i+1}_{timestamp}_{doc.filename}"
        doc_path = os.path.join(UPLOAD_DIR, doc_filename)
        doc_content = await doc.read()
        async with aiofiles.open(doc_path, 'wb') as f:
            await f.write(doc_content)
        supporting_files.append(doc_filename)

    saved_files["supporting_docs"] = supporting_files

    # 生成注册ID
    registration_id = f"REG{timestamp}"

    return {
        "message": "活动注册成功",
        "registration_id": registration_id,
        "participant_info": {
            "name": name,
            "email": email,
            "phone": phone
        },
        "event_info": {
            "type": event_type,
            "participant_count": participant_count,
            "special_requirements": special_requirements
        },
        "files": saved_files,
        "preferences": {
            "subscribed_to_newsletter": subscribe_newsletter
        },
        "registered_at": datetime.now()
    }

# ============ 数据库模拟 ============
products = []

# ============ 启动信息 ============
@app.on_event("startup")
async def startup_event():
    """应用启动时的初始化"""
    print("🚀 POST 请求示例 API 启动成功！")
    print(f"📁 上传目录: {UPLOAD_DIR}")
    print("📖 访问 http://127.0.0.1:8000/docs 查看交互式文档")
    print("\n📋 可用功能:")
    print("- 简单 POST 请求")
    print("- Pydantic 模型验证")
    print("- 嵌套模型处理")
    print("- 文件上传")
    print("- 批量操作")
    print("- 复杂表单处理")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

"""
启动命令：
uvicorn post_examples:app --reload

测试端点：
- 简单回显: POST /echo
- 联系表单: POST /contact
- 用户注册: POST /auth/register
- 用户资料: POST /users/profile
- 创建产品: POST /products
- 上传头像: POST /upload/avatar
- 批量文档: POST /upload/documents
- 批量操作: POST /bulk/users
- 活动注册: POST /event-registration

这个示例展示了：
1. 简单 POST 请求和表单处理
2. Pydantic 模型的高级验证
3. 嵌套模型和复杂数据结构
4. 文件上传和处理
5. 批量操作
6. 复杂的多部分表单
7. 错误处理和响应格式
8. 实际业务场景的应用
"""