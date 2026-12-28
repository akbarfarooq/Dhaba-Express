from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, computed_field, field_serializer, field_validator

from app.models import Status

Username = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{3,20}$")]
DishName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class UserCreate(BaseModel):
    username: Username
    password: str = Field(min_length=8, max_length=64)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class PublicModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserPublic(PublicModel):
    id: int
    username: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MenuFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_price: int | None = Field(default=None, gt=0)
    spicy: bool | None = None
    search: str | None = Field(default=None, max_length=80)


class DishPublic(PublicModel):
    id: int
    name: str
    price: int
    spicy: bool


class DishCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: DishName
    price: int = Field(gt=0, le=1_000_000)
    spicy: bool = False
    available: bool = True


class DishPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: DishName | None = None
    price: int | None = Field(default=None, gt=0, le=1_000_000)
    spicy: bool | None = None
    available: bool | None = None


class DishStaff(DishPublic):
    available: bool


class OrderItemIn(BaseModel):
    dish_id: int = Field(ge=1)
    quantity: int = Field(default=1, ge=1, le=20, strict=True)


class OrderCreate(BaseModel):
    items: list[OrderItemIn] = Field(min_length=1, max_length=10)
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=200)]
    note: str | None = Field(default=None, max_length=200)

    @field_validator("items")
    @classmethod
    def validate_distinct_dishes(cls, items):
        if len({item.dish_id for item in items}) != len(items):
            raise ValueError("Each dish may appear only once")
        return items


class OrderItemPublic(PublicModel):
    dish_id: int
    dish_name: str
    quantity: int
    unit_price: int
    line_total: int


class OrderPublic(PublicModel):
    id: int
    status: Status
    total: int
    address: str
    note: str | None
    delivery_minutes: int | None
    created_at: datetime
    items: list[OrderItemPublic]

    @computed_field
    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    @field_serializer("created_at", when_used="json")
    def timestamp(self, value: datetime) -> str:
        return value.replace(tzinfo=UTC).isoformat()


class OrderFilter(BaseModel):
    limit: int = Field(default=20, ge=1, le=50)
    offset: int = Field(default=0, ge=0)
    status: Status | None = None


class StatusEvent(PublicModel):
    order_id: int
    status: Status
    delivery_minutes: int | None = None


class SalesReport(BaseModel):
    orders: int
    by_status: dict[str, int]
    revenue: int
    best_seller: str | None


class CookStarted(BaseModel):
    waiting: int
