# Pydantic 模型详解

## 📋 学习目标
- 深入理解 Pydantic 模型的核心概念
- 掌握高级验证技巧和自定义验证器
- 学会处理复杂的数据关系和嵌套模型
- 了解模型配置和最佳实践

## 🎯 前置知识
- 已完成 [请求体处理](02_请求体处理.md)
- 了解 Python 类型提示的基础知识

## 🤔 什么是 Pydantic？

Pydantic 是一个 Python 数据验证库，提供：

- **类型验证**：基于 Python 类型提示的自动验证
- **数据解析**：自动转换和解析输入数据
- **性能优异**：使用 Rust 编写的核心，速度极快
- **IDE 支持**：完整的自动补全和类型检查
- **简洁易用**：声明式语法，易于理解和维护

**FastAPI + Pydantic = 强大组合**
- FastAPI 使用 Pydantic 进行数据验证
- 自动生成 API 文档
- 类型安全的代码编辑体验

## 🚀 Pydantic 模型基础

### 基本模型定义

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class User(BaseModel):
    id: int
    name: str
    email: str
    age: Optional[int] = None
    is_active: bool = True
    created_at: Optional[datetime] = None

# 使用模型
user = User(id=1, name="张三", email="zhangsan@example.com", age=25)
print(user.name)           # 输出: 张三
print(user.dict())         # 输出字典
print(user.json())         # 输出 JSON 字符串
```

### 字段配置

```python
from pydantic import BaseModel, Field

class Product(BaseModel):
    # 基本字段配置
    name: str = Field(..., description="产品名称")
    price: float = Field(..., gt=0, description="价格必须大于0")

    # 带默认值的字段
    description: str = Field("", max_length=500, description="产品描述")
    in_stock: bool = Field(True, description="是否有库存")

    # 带别名的字段
    product_id: int = Field(..., alias="productId")

    # 数值字段
    discount: float = Field(0.0, ge=0, le=1, description="折扣率 0-1")
    rating: Optional[float] = Field(None, ge=0, le=5, description="评分 0-5")

    class Config:
        # 允许通过别名赋值
        allow_population_by_field_name = True
        # JSON 输出时使用字段名而不是别名
        allow_population_by_alias = True

# 使用别名创建
product = Product(
    productId=123,  # 使用别名
    name="笔记本电脑",
    price=5999.99
)
```

## 🎨 高级验证器

### 自定义验证器

```python
from pydantic import BaseModel, validator, Field
from typing import Optional
import re
from datetime import date, datetime

class UserRegistration(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: str
    password: str
    confirm_password: str
    birth_date: Optional[date] = None
    phone: Optional[str] = None

    # 单字段验证
    @validator('username')
    def username_alphanumeric(cls, v):
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('用户名只能包含字母、数字和下划线')
        return v.lower()

    @validator('email')
    def email_lowercase(cls, v):
        return v.lower()

    @validator('phone')
    def phone_format(cls, v):
        if v and not re.match(r'^1[3-9]\d{9}$', v):
            raise ValueError('请输入有效的手机号码')
        return v

    # 跨字段验证
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'password' in values and v != values['password']:
            raise ValueError('密码确认不匹配')
        return v

    @validator('birth_date')
    def age_validation(cls, v):
        if v:
            today = date.today()
            age = today.year - v.year - ((today.month, today.day) < (v.month, v.day))
            if age < 13:
                raise ValueError('年龄必须大于13岁')
            if age > 120:
                raise ValueError('年龄不能超过120岁')
        return v

    # 预处理验证器
    @validator('password', pre=True)
    def password_strip(cls, v):
        return v.strip() if isinstance(v, str) else v

# 测试
try:
    user = UserRegistration(
        username="TestUser123",
        email="TEST@EXAMPLE.COM",
        password="  MyPassword123  ",
        confirm_password="MyPassword123",
        birth_date="1990-01-01"
    )
    print("验证成功:", user.username)  # 输出: testuser123
except Exception as e:
    print("验证失败:", e)
```

### 复杂验证逻辑

```python
from pydantic import BaseModel, validator
from typing import List, Optional, Dict, Any
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"
    MODERATOR = "moderator"

class Permission(BaseModel):
    resource: str
    actions: List[str]

class UserWithPermissions(BaseModel):
    username: str
    role: UserRole
    permissions: List[Permission] = []
    metadata: Dict[str, Any] = {}

    @validator('permissions', each_item=False)
    def validate_permissions(cls, v, values):
        role = values.get('role')

        if role == UserRole.ADMIN:
            # 管理员可以有所有权限
            return v

        if role == UserRole.USER:
            # 普通用户只能有读取权限
            for perm in v:
                for action in perm.actions:
                    if action not in ['read', 'view']:
                        raise ValueError('普通用户只能有读取权限')

        return v

    @validator('metadata')
    def metadata_structure(cls, v):
        allowed_keys = ['department', 'level', 'last_login']
        for key in v:
            if key not in allowed_keys:
                raise ValueError(f'不允许的元数据字段: {key}')
        return v

# 测试
user = UserWithPermissions(
    username="testuser",
    role=UserRole.USER,
    permissions=[
        Permission(resource="posts", actions=["read", "view"]),
        Permission(resource="comments", actions=["read"])
    ],
    metadata={"department": "IT", "level": 2}
)
```

## 🔧 嵌套模型和关系

### 嵌套模型定义

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class Address(BaseModel):
    street: str = Field(..., min_length=5)
    city: str
    state: Optional[str] = None
    country: str = Field(..., min_length=2)
    postal_code: str = Field(..., regex=r'^\d{5,10}$')
    is_primary: bool = False

    class Config:
        schema_extra = {
            "example": {
                "street": "朝阳区建国路88号",
                "city": "北京",
                "country": "中国",
                "postal_code": "100020",
                "is_primary": True
            }
        }

class ContactInfo(BaseModel):
    email: str
    phone: Optional[str] = Field(None, regex=r'^1[3-9]\d{9}$')
    address: Optional[Address] = None

class User(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    contact_info: ContactInfo
    addresses: List[Address] = []
    created_at: datetime
    updated_at: Optional[datetime] = None

    @validator('addresses')
    def at_least_one_primary_address(cls, v):
        if not any(addr.is_primary for addr in v):
            raise ValueError('至少需要一个主要地址')
        return v

# 使用嵌套模型
user_data = {
    "id": 1,
    "username": "zhangsan",
    "contact_info": {
        "email": "zhangsan@example.com",
        "phone": "13800138000",
        "address": {
            "street": "朝阳区建国路88号",
            "city": "北京",
            "country": "中国",
            "postal_code": "100020",
            "is_primary": True
        }
    },
    "addresses": [
        {
            "street": "朝阳区建国路88号",
            "city": "北京",
            "country": "中国",
            "postal_code": "100020",
            "is_primary": True
        }
    ],
    "created_at": "2024-01-20T10:00:00Z"
}

user = User(**user_data)
print(user.contact_info.address.city)  # 输出: 北京
```

### 递归模型

```python
from typing import List, Optional

class Category(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None
    children: List['Category'] = []

    # 解决前向引用
    Category.update_forward_refs()

# 使用递归模型
category_tree = Category(
    id=1,
    name="电子产品",
    children=[
        Category(
            id=2,
            name="电脑",
            parent_id=1,
            children=[
                Category(id=4, name="笔记本", parent_id=2),
                Category(id=5, name="台式机", parent_id=2)
            ]
        ),
        Category(
            id=3,
            name="手机",
            parent_id=1,
            children=[
                Category(id=6, name="智能手机", parent_id=3)
            ]
        )
    ]
)
```

## 🎯 模型配置和选项

### 常用配置选项

```python
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

class ConfigurableModel(BaseModel):
    name: str
    description: Optional[str] = None
    metadata: Dict[str, Any] = {}
    created_at: datetime

    class Config:
        # 1. 字段别名设置
        allow_population_by_field_name = True  # 允许使用字段名赋值
        allow_population_by_alias = True       # 允许使用别名赋值

        # 2. 验证设置
        validate_assignment = True             # 赋值时也进行验证
        extra = "forbid"                      # 禁止额外字段 ("ignore", "allow", "forbid")

        # 3. JSON 编码设置
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

        # 4. 模式设置
        schema_extra = {
            "example": {
                "name": "示例产品",
                "description": "这是一个示例",
                "metadata": {"category": "test"},
                "created_at": "2024-01-20T10:00:00Z"
            }
        }

        # 5. 字段排序
        fields = {
            "name": {"title": "产品名称"},
            "description": {"title": "描述", "description": "产品详细描述"}
        }

        # 6. ORM 模式
        orm_mode = True  # 支持从 ORM 对象创建模型实例

# 测试配置
model = ConfigurableModel(
    name="测试",
    created_at=datetime.now(),
    extra_field="不应该允许"  # 这会引发错误，因为 extra="forbid"
)
```

### 动态模型创建

```python
from pydantic import create_model, Field

# 动态创建模型
def create_user_model(fields_config: dict):
    """
    根据配置动态创建用户模型
    """
    fields = {}

    for field_name, field_config in fields_config.items():
        field_type = field_config['type']
        default_value = field_config.get('default', ...)

        if 'validators' in field_config:
            # 添加验证器
            field_value = (field_type, Field(default_value, **field_config.get('field_params', {})))
        else:
            field_value = (field_type, Field(default_value, **field_config.get('field_params', {})))

        fields[field_name] = field_value

    return create_model('DynamicUser', **fields)

# 使用动态模型
user_fields = {
    'username': {
        'type': str,
        'field_params': {'min_length': 3, 'max_length': 20}
    },
    'email': {
        'type': str,
        'field_params': {'regex': r'^[^@]+@[^@]+\.[^@]+$'}
    },
    'age': {
        'type': int,
        'default': None,
        'field_params': {'ge': 0, 'le': 150}
    }
}

DynamicUser = create_user_model(user_fields)
user = DynamicUser(username="test", email="test@example.com", age=25)
```

## 🛠️ 实际应用示例

### 电商产品模型

```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Union
from decimal import Decimal
from datetime import datetime
from enum import Enum

class ProductStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DRAFT = "draft"

class ProductImage(BaseModel):
    url: str = Field(..., regex=r'^https?://.+')
    alt_text: Optional[str] = None
    is_primary: bool = False
    width: Optional[int] = Field(None, ge=1)
    height: Optional[int] = Field(None, ge=1)

class ProductVariant(BaseModel):
    sku: str = Field(..., min_length=1)
    name: str
    price: Decimal = Field(..., gt=0)
    compare_price: Optional[Decimal] = Field(None, gt=0)
    inventory: int = Field(..., ge=0)
    weight: Optional[Decimal] = Field(None, gt=0)
    attributes: Dict[str, str] = {}

class Product(BaseModel):
    id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=10)
    short_description: Optional[str] = Field(None, max_length=500)
    handle: str = Field(..., regex=r'^[a-z0-9-]+$')
    status: ProductStatus = ProductStatus.DRAFT
    category_id: int
    tags: List[str] = Field(default=[], max_items=10)
    images: List[ProductImage] = Field(default=[], max_items=10)
    variants: List[ProductVariant] = Field(..., min_items=1)
    seo_title: Optional[str] = Field(None, max_length=60)
    seo_description: Optional[str] = Field(None, max_length=160)
    metadata: Dict[str, Union[str, int, float, bool]] = {}
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @validator('handle')
    def handle_unique(cls, v):
        # 在实际应用中，这里会检查数据库中的唯一性
        reserved_handles = ['admin', 'api', 'www', 'mail']
        if v.lower() in reserved_handles:
            raise ValueError(f'"{v}" 是保留的句柄')
        return v.lower()

    @validator('images')
    def at_least_one_primary_image(cls, v):
        if v and not any(img.is_primary for img in v):
            raise ValueError('至少需要一张主要图片')
        return v

    @validator('variants')
    def unique_skus(cls, v):
        skus = [variant.sku for variant in v]
        if len(skus) != len(set(skus)):
            raise ValueError('SKU 必须唯一')
        return v

    @validator('seo_title')
    def seo_title_optional(cls, v, values):
        if not v and 'title' in values:
            # 如果没有设置 SEO 标题，使用产品标题
            return values['title']
        return v

    class Config:
        json_encoders = {
            Decimal: str
        }
        schema_extra = {
            "example": {
                "title": "高端笔记本电脑",
                "description": "这是一款性能强大的笔记本电脑...",
                "handle": "premium-laptop",
                "status": "active",
                "category_id": 1,
                "tags": ["电脑", "笔记本", "高端"],
                "variants": [
                    {
                        "sku": "LAPTOP-001",
                        "name": "16GB RAM 512GB SSD",
                        "price": "5999.99",
                        "inventory": 10
                    }
                ]
            }
        }

# 使用产品模型
product = Product(
    title="高端笔记本电脑",
    description="这是一款性能强大的笔记本电脑，适合专业人士使用...",
    handle="premium-laptop",
    status=ProductStatus.ACTIVE,
    category_id=1,
    tags=["电脑", "笔记本", "高端"],
    variants=[
        ProductVariant(
            sku="LAPTOP-001",
            name="16GB RAM 512GB SSD",
            price=Decimal("5999.99"),
            inventory=10
        )
    ]
)
```

### API 响应模型

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Generic, TypeVar
from datetime import datetime

T = TypeVar('T')

class APIResponse(BaseModel, Generic[T]):
    success: bool = True
    message: str = "操作成功"
    data: Optional[T] = None
    errors: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    limit: int = Field(..., ge=1, le=100)
    pages: int = Field(..., ge=0)
    has_next: bool
    has_prev: bool

class UserSummary(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

class UserDetail(UserSummary):
    bio: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

# 在 FastAPI 中使用
@app.get("/users/{user_id}", response_model=APIResponse[UserDetail])
async def get_user(user_id: int):
    user_data = {
        "id": user_id,
        "username": "testuser",
        "email": "test@example.com",
        "full_name": "测试用户",
        "created_at": datetime.now()
    }
    return APIResponse(data=UserDetail(**user_data))

@app.get("/users", response_model=APIResponse[PaginatedResponse[UserSummary]])
async def get_users(page: int = 1, limit: int = 10):
    users = [
        UserSummary(id=1, username="user1", email="user1@example.com"),
        UserSummary(id=2, username="user2", email="user2@example.com")
    ]

    total = len(users)
    pages = (total + limit - 1) // limit

    paginated_data = PaginatedResponse(
        items=users,
        total=total,
        page=page,
        limit=limit,
        pages=pages,
        has_next=page < pages,
        has_prev=page > 1
    )

    return APIResponse(data=paginated_data)
```

## ✅ 练习

### 练习 1：创建复杂的订单模型
```python
# 实现订单系统模型：
# - Order：订单基本信息
# - OrderItem：订单项
# - Customer：客户信息
# - ShippingAddress：收货地址
# - PaymentInfo：支付信息
# 包含验证规则和业务逻辑
```

### 练习 2：创建动态表单模型
```python
# 实现动态表单系统：
# - FormField：表单字段定义
# - FormValidation：字段验证规则
# - FormData：表单数据
# - FormSchema：完整表单结构
# 支持不同类型的字段和验证规则
```

### 练习 3：创建多层嵌套模型
```python
# 实现组织架构模型：
# - Organization：组织
# - Department：部门
# - Employee：员工
# - Position：职位
# 支持递归关系和复杂验证
```

## 🔍 常见问题

### Q: 如何处理循环引用？
A: 使用前向引用和 `update_forward_refs()` 方法。

### Q: 如何进行条件验证？
A: 在验证器中检查其他字段的值，根据条件执行不同的验证逻辑。

### Q: 如何处理大数据集的性能问题？
A: 使用 `validate_assignment=False` 避免每次赋值都验证，或使用 `constr` 等约束类型。

### Q: 如何自定义错误消息？
A: 在 `ValueError` 中提供自定义消息，或使用 `Field` 的 `description` 参数。

## 🎉 总结

通过本节学习，你已经掌握：
- ✅ Pydantic 模型的核心概念
- ✅ 高级验证器和自定义验证
- ✅ 嵌套模型和递归关系
- ✅ 模型配置和选项
- ✅ 动态模型创建
- ✅ 实际业务场景的应用
- ✅ API 响应模型的设计

## 🚀 下一步

现在你掌握了 Pydantic 模型的高级用法，让我们学习 [表单数据处理](04_表单数据.md)！

---

**💡 小贴士**：Pydantic 是 FastAPI 的核心组件，掌握它的高级特性可以让你构建更强大、更安全的 API。记住要合理使用验证器，避免过度复杂的验证逻辑影响性能！