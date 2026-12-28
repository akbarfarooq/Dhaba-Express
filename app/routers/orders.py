import asyncio
from time import monotonic
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import update
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.config import get_settings
from app.database import SessionDep, engine
from app.errors import BadOrder, DhabaError, OrderNotFound
from app.models import TERMINAL, Dish, Order, OrderItem, StatusChange
from app.schemas import OrderCreate, OrderFilter, OrderPublic, StatusEvent
from app.security import CurrentUser

router = APIRouter(prefix="/orders", tags=["orders"])
OrderId = Annotated[int, Path(ge=1)]


def get_owned_order(order_id: OrderId, user: CurrentUser, session: SessionDep) -> Order:
    order = session.get(Order, order_id)
    if order is None or (order.user_id != user.id and user.role != "staff"):
        raise OrderNotFound()
    return order


OwnedOrder = Annotated[Order, Depends(get_owned_order)]


@router.post("", status_code=201)
def create_order(body: OrderCreate, user: CurrentUser, session: SessionDep) -> OrderPublic:
    ids = [item.dish_id for item in body.items]
    dishes = {dish.id: dish for dish in session.exec(select(Dish).where(Dish.id.in_(ids)))}
    lines = []
    for item in body.items:
        dish = dishes.get(item.dish_id)
        if dish is None:
            raise BadOrder(f"We do not sell dish {item.dish_id}")
        if not dish.available:
            raise BadOrder(f"{dish.name} is sold out today")
        lines.append(OrderItem(
            dish_id=dish.id, dish_name=dish.name, quantity=item.quantity, unit_price=dish.price,
            line_total=item.quantity * dish.price,
        ))
    order = Order(
        user_id=user.id, address=body.address, note=body.note, total=sum(line.line_total for line in lines), items=lines,
    )
    session.add(order)
    session.commit()
    return OrderPublic.model_validate(order)


@router.get("")
def list_orders(filters: Annotated[OrderFilter, Query()], user: CurrentUser, session: SessionDep) -> list[OrderPublic]:
    query = select(Order).where(Order.user_id == user.id).options(selectinload(Order.items))
    if filters.status is not None:
        query = query.where(Order.status == filters.status)
    query = query.order_by(Order.created_at.desc(), Order.id.desc()).offset(filters.offset).limit(filters.limit)
    return [OrderPublic.model_validate(order) for order in session.exec(query)]


@router.get("/{order_id}")
def read_order(order: OwnedOrder) -> OrderPublic:
    return OrderPublic.model_validate(order)


class CancellationConflict(DhabaError):
    status_code = 409


@router.post("/{order_id}/cancel")
def cancel_order(order: OwnedOrder, session: SessionDep) -> OrderPublic:
    changed = session.execute(
        update(Order).where(Order.id == order.id, Order.status == "placed")
        .values(status="cancelled").returning(Order.id)
    ).scalar_one_or_none()
    if changed is None:
        raise CancellationConflict("Only placed orders can be cancelled")
    session.add(StatusChange(order_id=changed, status="cancelled"))
    session.commit()
    return OrderPublic.model_validate(order)


def current_status(order_id: int) -> tuple[int, StatusEvent]:
    with Session(engine) as session:
        last_change = session.exec(
            select(StatusChange).where(StatusChange.order_id == order_id).order_by(StatusChange.id.desc()).limit(1)
        ).first()
        order = session.get(Order, order_id)
        return (
            last_change.id if last_change else 0,
            StatusEvent(order_id=order_id, status=last_change.status if last_change else order.status,
                        delivery_minutes=last_change.delivery_minutes if last_change else order.delivery_minutes),
        )


def changes_after(order_id: int, cursor: int) -> list[tuple[int, StatusEvent]]:
    with Session(engine) as session:
        rows = session.exec(
            select(StatusChange).where(StatusChange.order_id == order_id, StatusChange.id > cursor)
            .order_by(StatusChange.id).limit(100)
        )
        return [(row.id, StatusEvent.model_validate(row)) for row in rows]


async def stream_status(request: Request, order_id: int, initial: tuple[int, StatusEvent]):
    settings = get_settings()
    deadline = monotonic() + settings.events_max_seconds
    cursor, event = initial
    yield f"data: {event.model_dump_json()}\n\n"
    if event.status in TERMINAL:
        return
    while monotonic() < deadline and not await request.is_disconnected():
        for cursor, event in await asyncio.to_thread(changes_after, order_id, cursor):
            yield f"data: {event.model_dump_json()}\n\n"
            if event.status in TERMINAL:
                return
        await asyncio.sleep(settings.poll_seconds)


@router.get("/{order_id}/events")
def order_events(request: Request, order: OwnedOrder) -> StreamingResponse:
    order_id = order.id
    return StreamingResponse(
        stream_status(request, order_id, current_status(order_id)), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
