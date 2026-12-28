from datetime import UTC, datetime
from typing import Literal

from sqlmodel import Field, Relationship, SQLModel

Status = Literal["placed", "paying", "paid", "cooking", "delivered", "failed", "cancelled"]
TERMINAL = frozenset({"delivered", "failed", "cancelled"})


def utcnow() -> datetime:
    return datetime.now(UTC)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password_hash: str
    role: str = "customer"
    failed_attempts: int = 0
    locked_until: datetime | None = None


class Dish(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    price: int
    spicy: bool = False
    available: bool = True


class Order(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    status: str = Field(default="placed", index=True)
    total: int
    address: str
    note: str | None = None
    delivery_minutes: int | None = None
    created_at: datetime = Field(default_factory=utcnow)
    items: list["OrderItem"] = Relationship(back_populates="order")


class OrderItem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    order_id: int | None = Field(default=None, foreign_key="order.id", index=True)
    dish_id: int = Field(foreign_key="dish.id")
    dish_name: str
    quantity: int
    unit_price: int
    line_total: int
    order: Order | None = Relationship(back_populates="items")


class StatusChange(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="order.id", index=True)
    status: str
    delivery_minutes: int | None = None


class DishPhoto(SQLModel, table=True):
    dish_id: int = Field(primary_key=True, foreign_key="dish.id")
    media_type: str
    data: bytes


class ChatMessage(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="order.id", index=True)
    author: str
    text: str
    created_at: datetime = Field(default_factory=utcnow)


class RefreshSession(SQLModel, table=True):
    digest: str = Field(primary_key=True, max_length=64)
    user_id: int = Field(foreign_key="user.id", index=True)
    expires_at: datetime = Field(index=True)
