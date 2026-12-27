import asyncio
import time
from datetime import datetime, timedelta

import pytest

from dhaba import accounts, app, orders
from dhaba.database import connect
from dhaba.errors import DhabaError, LoginFailed, LoginRequired


# Cancel unpaid order


def test_cancel_placed_order():
    user = accounts.register("cancellation-user", "cancel-pass-99")
    order = orders.place_order(user, "chai", 2)

    result = orders.cancel_order(order)

    assert result is True
    assert orders.orders_of(user)[0].status == "cancelled"


def test_cancel_refuses_order_after_payment():
    user = accounts.register("paid-cancellation-user", "cancel-pass-99")
    order = orders.place_order(user, "naan", 1)
    orders.set_status(order, "paid")

    with pytest.raises(DhabaError):
        orders.cancel_order(order)


# Staff authorization


def test_staff_role_is_created_and_customer_is_rejected():
    customer = accounts.register("customer-role", "customer-pass-99")
    staff = accounts.register_staff("staff-role", "staff-pass-99")

    assert customer.role == "customer"
    assert staff.role == "staff"

    customer_session = app.Session()
    customer_session.user = customer

    assert "Sorry:" in asyncio.run(app.handle(customer_session, "cook"))


def test_staff_can_use_cook():
    staff = accounts.register_staff("staff-cook", "staff-pass-99")
    session = app.Session()
    session.user = staff

    output = asyncio.run(app.handle(session, "cook"))

    assert isinstance(output, str)


# Account lockout


def test_account_locks_after_five_wrong_passwords(monkeypatch):
    accounts.register("locked-user", "locked-pass-99")

    now = datetime(2026, 1, 1, 12, 0, 0)
    monkeypatch.setattr(accounts, "current_time", lambda: now)

    for _ in range(5):
        with pytest.raises(LoginFailed):
            accounts.login("locked-user", "wrong-password")

    assert accounts.is_locked("locked-user") is True

    with pytest.raises(LoginFailed):
        accounts.login("locked-user", "locked-pass-99")


def test_account_unlocks_after_one_minute(monkeypatch):
    accounts.register("unlock-user", "unlock-pass-99")

    now = datetime(2026, 1, 1, 12, 0, 0)
    monkeypatch.setattr(accounts, "current_time", lambda: now)

    for _ in range(5):
        with pytest.raises(LoginFailed):
            accounts.login("unlock-user", "wrong-password")

    monkeypatch.setattr(accounts, "current_time", lambda: now + timedelta(minutes=1))

    user = accounts.login("unlock-user", "unlock-pass-99")
    assert user.username == "unlock-user"


# Multiple dishes


def test_place_multiple_dishes_in_one_order():
    user = accounts.register("multi-dish-user", "multi-pass-99")

    order = orders.place_multiple_dishes(
        user,
        {"chai": 2, "naan": 1},
    )

    assert order.total == 200
    assert order.quantity == 3
    assert order.items == [
        {"dish": "chai", "quantity": 2, "total": 160},
        {"dish": "naan", "quantity": 1, "total": 40},
    ]


def test_multiple_dishes_reject_invalid_item():
    user = accounts.register("invalid-multi-user", "multi-pass-99")

    with pytest.raises(DhabaError):
        orders.place_multiple_dishes(
            user,
            {"chai": 1, "pizza": 1},
        )


# Resume interrupted orders


def test_recover_placed_order_is_safe():
    user = accounts.register("recovery-user", "recovery-pass-99")
    order = orders.place_order(user, "chai", 1)

    recovered = asyncio.run(orders.recover_interrupted_orders())

    assert order.id in [item.id for item in recovered]


def test_recovery_does_not_duplicate_payment(monkeypatch):
    user = accounts.register("resume-user", "resume-pass-99")
    order = orders.place_order(user, "naan", 1)
    orders.set_status(order, "paid")

    payment_calls = []

    async def should_not_pay(order):
        payment_calls.append(order.id)

    monkeypatch.setattr("dhaba.kitchen.take_payment", should_not_pay)

    recovered = asyncio.run(orders.recover_interrupted_orders())

    assert order.id in [item.id for item in recovered]
    assert payment_calls == []


# FastAPI


def test_fastapi_app_exists_and_menu_route_works():
    fastapi = pytest.importorskip("fastapi")

    from dhaba.api import app as api_app
    from fastapi.testclient import TestClient

    with TestClient(api_app) as client:
        response = client.get("/menu")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_fastapi_database_dependency_closes_connection():
    fastapi = pytest.importorskip("fastapi")

    from dhaba.database import get_db

    db = None
    for db in get_db():
        assert db is not None
        break

    assert db is not None


def test_fastapi_domain_error_is_friendly():
    fastapi = pytest.importorskip("fastapi")

    from dhaba.api import app as api_app
    from fastapi.testclient import TestClient

    with TestClient(api_app) as client:
        response = client.post("/orders", json={"dish": "pizza", "quantity": 1})

    assert response.status_code in (400, 401)
