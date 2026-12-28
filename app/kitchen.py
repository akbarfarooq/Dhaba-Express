import asyncio
from threading import BoundedSemaphore
from time import monotonic

import httpx2
from sqlalchemy import text, update
from sqlmodel import Session, select

from app.config import get_settings
from app.database import SQLITE, engine
from app.errors import PaymentFailed
from app.models import Order, StatusChange
from app.services import delivery_minutes, take_payment

local_stoves = BoundedSemaphore(get_settings().stoves)
worker_slots = BoundedSemaphore(2)
PENDING = ("paying", "paid", "cooking")


def claim_waiting_orders() -> list[int]:
    with Session(engine) as session:
        ids = list(session.execute(
            update(Order).where(Order.status == "placed").values(status="paying").returning(Order.id)
        ).scalars())
        session.add_all(StatusChange(order_id=order_id, status="paying") for order_id in ids)
        session.commit()
        return ids


def set_status(order_id: int, status: str, minutes: int | None = None) -> None:
    with Session(engine) as session:
        order = session.get(Order, order_id)
        if order is not None and order.status != status:
            order.status = status
            order.delivery_minutes = minutes
            session.add(StatusChange(order_id=order_id, status=status, delivery_minutes=minutes))
            session.commit()


def order_state(order_id: int) -> tuple[str, int] | None:
    with Session(engine) as session:
        order = session.get(Order, order_id)
        return (order.status, order.total) if order is not None else None


async def cook_dish(order_id: int) -> None:
    await asyncio.sleep(get_settings().cook_seconds)


async def pay_order(order_id: int, amount: int) -> bool:
    try:
        await take_payment(order_id, amount)
    except PaymentFailed:
        set_status(order_id, "failed")
        return False
    set_status(order_id, "paid")
    return True


async def finish_order(order_id: int, minutes: int) -> None:
    set_status(order_id, "cooking")
    await cook_dish(order_id)
    set_status(order_id, "delivered", minutes)


async def process_local(order_id: int, minutes: int) -> None:
    state = order_state(order_id)
    if state is None or state[0] != "paying" or not await pay_order(order_id, state[1]):
        return
    while not local_stoves.acquire(blocking=False):
        await asyncio.sleep(0.01)
    try:
        await finish_order(order_id, minutes)
    finally:
        local_stoves.release()


def try_lock(session: Session, namespace: int, resource: int) -> bool:
    return session.execute(
        text("SELECT pg_try_advisory_xact_lock(:namespace, :resource)"),
        {"namespace": namespace, "resource": resource},
    ).scalar_one()


async def process_postgres(order_id: int, minutes: int, deadline: float) -> None:
    if not worker_slots.acquire(blocking=False):
        return
    try:
        # PostgreSQL transaction locks release automatically if an invocation dies.
        with Session(engine) as locks:
            if not try_lock(locks, 42001, order_id):
                return
            state = order_state(order_id)
            if state is None or state[0] not in PENDING:
                return
            if state[0] == "paying" and not await pay_order(order_id, state[1]):
                return
            while monotonic() < deadline:
                for slot in range(get_settings().stoves):
                    if try_lock(locks, 42002, slot):
                        await finish_order(order_id, minutes)
                        return
                await asyncio.sleep(0.1)
    finally:
        worker_slots.release()


def pending_orders() -> list[int]:
    with Session(engine) as session:
        return list(session.exec(select(Order.id).where(Order.status.in_(PENDING)).order_by(Order.id).limit(100)))


async def process_all(claimed: list[int], client: httpx2.AsyncClient) -> None:
    if not claimed:
        return
    minutes = await delivery_minutes(client)
    async with asyncio.TaskGroup() as group:
        if SQLITE:
            for order_id in claimed:
                group.create_task(process_local(order_id, minutes))
        else:
            remaining = iter(claimed)
            deadline = monotonic() + 40

            async def run_pending() -> None:
                while monotonic() < deadline:
                    order_id = next(remaining, None)
                    if order_id is None:
                        return
                    await process_postgres(order_id, minutes, deadline)

            for _ in range(2):
                group.create_task(run_pending())
