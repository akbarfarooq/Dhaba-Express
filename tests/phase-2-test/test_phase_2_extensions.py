import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from threading import Barrier

import pytest
from helpers import place, signup, staff_headers
from PIL import Image
from sqlmodel import Session, select
from starlette.websockets import WebSocketDisconnect

from app import kitchen, payment_company, security
from app.database import engine
from app.models import RefreshSession
from app.routers.auth import COOKIE


def test_staff_menu_and_photo_keep_public_fields_and_order_prices(client):
    staff = staff_headers(client)
    customer = signup(client)
    body = {"name": "Samosa", "price": 100}
    assert client.post("/menu", json=body).status_code == 401
    assert client.post("/menu", headers=customer, json=body).status_code == 403
    response = client.post("/menu", headers=staff, json=body)
    assert response.status_code == 201
    dish_id = response.json()["id"]
    previous = place(client, customer, {dish_id: 2}).json()
    assert client.patch(f"/menu/{dish_id}", headers=staff, json={"price": 120}).status_code == 200
    assert place(client, customer, {dish_id: 2}).json()["total"] == 240
    assert client.get(f"/orders/{previous['id']}", headers=customer).json()["total"] == 200

    file = BytesIO()
    Image.new("RGB", (2, 2), color="beige").save(file, "PNG")
    photo = ("dish.png", file.getvalue(), "image/png")
    url = f"/menu/{dish_id}/photo"
    assert client.put(url, headers=customer, files={"photo": photo}).status_code == 403
    assert client.put(url, headers=staff, files={"photo": ("bad.png", b"bad", "image/png")}).status_code == 415
    assert client.put(url, headers=staff, files={"photo": photo}).status_code == 204
    assert client.get(url).content == file.getvalue()
    assert set(client.get(f"/menu/{dish_id}").json()) == {"id", "name", "price", "spicy"}


def test_lockout_resets_after_success(client, monkeypatch):
    signup(client)
    start = security.utcnow()
    monkeypatch.setattr(security, "utcnow", lambda: start)
    good = {"username": "sara", "password": "chai-lover-99"}
    bad = {**good, "password": "wrong"}
    for _ in range(4):
        assert client.post("/auth/token", data=bad).status_code == 401
    assert client.post("/auth/token", data=good).status_code == 200
    for _ in range(5):
        assert client.post("/auth/token", data=bad).status_code == 401
    response = client.post("/auth/token", data=good)
    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect username or password"}
    monkeypatch.setattr(security, "utcnow", lambda: start + timedelta(minutes=1))
    assert client.post("/auth/token", data=good).status_code == 200


def test_refresh_rotates_and_logout_revokes(client):
    signup(client)
    old = client.cookies.get(COOKIE)
    assert client.get("/auth/me", headers={
        "Authorization": f"Bearer {security.create_access_token('sara', minutes=-1)}",
    }).status_code == 401
    response = client.post("/auth/refresh")
    assert response.status_code == 200
    new = client.cookies.get(COOKIE)
    assert new != old
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {response.json()['access_token']}"}).status_code == 200
    assert client.post("/auth/refresh", headers={"Cookie": f"{COOKIE}={old}"}).status_code == 401
    assert client.post("/auth/logout").status_code == 204
    assert client.post("/auth/refresh", headers={"Cookie": f"{COOKIE}={new}"}).status_code == 401


def test_refresh_rejects_an_expired_session_and_unapproved_origin(client):
    signup(client)
    assert client.post("/auth/refresh", headers={"Origin": "https://unapproved.example"}).status_code == 403
    with Session(engine) as session:
        refresh = session.exec(select(RefreshSession)).one()
        refresh.expires_at = security.utcnow() - timedelta(seconds=1)
        session.commit()
    assert client.post("/auth/refresh").status_code == 401


def test_chat_live_and_history_require_order_access(client):
    customer = signup(client)
    other = signup(client, "other")
    staff = staff_headers(client)
    order_id = place(client, customer, {1: 1}).json()["id"]
    path = f"/orders/{order_id}/chat"

    def identify(socket, headers, cursor=0):
        socket.send_json({"token": headers["Authorization"].split()[1], "last_seen_id": cursor})

    with client.websocket_connect(path) as owner, client.websocket_connect(path) as kitchen:
        identify(owner, customer)
        identify(kitchen, staff)
        owner.send_json({"text": "Please ring the bell"})
        message = owner.receive_json()
        assert kitchen.receive_json() == message
        assert message["author"] == "sara"
    with client.websocket_connect(path) as kitchen:
        identify(kitchen, staff, message["id"])
        kitchen.send_json({"text": "Will do"})
        assert kitchen.receive_json()["text"] == "Will do"
    with client.websocket_connect(path) as owner:
        identify(owner, customer)
        assert owner.receive_json()["text"] == "Please ring the bell"
        assert owner.receive_json()["text"] == "Will do"
    with client.websocket_connect(path) as unauthorized:
        identify(unauthorized, other)
        with pytest.raises(WebSocketDisconnect) as error:
            unauthorized.receive_json()
        assert error.value.code == 1008


def test_public_mcp_menu_filters_and_uses_current_database(client):
    headers = {"Accept": "application/json, text/event-stream", "Host": "localhost"}
    listed = client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert listed.status_code == 200
    assert "list_menu" in listed.text
    staff = staff_headers(client)
    assert client.post("/menu", headers=staff, json={"name": "Pakora", "price": 90}).status_code == 201
    result = client.post("/mcp", headers=headers, json={
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "list_menu", "arguments": {"search": "pakora"}},
    })
    assert result.status_code == 200
    assert "Pakora" in result.text and "Nihari" not in result.text


def test_overlapping_kitchen_batches_share_stoves_and_pay_once(client, monkeypatch):
    customer = signup(client)
    staff = staff_headers(client)
    charges = []
    cooking = 0
    peak = 0

    async def charge(order_id, amount):
        charges.append(order_id)
        return "PAID"

    async def cook(order_id):
        nonlocal cooking, peak
        cooking += 1
        peak = max(peak, cooking)
        try:
            await asyncio.sleep(0.1)
        finally:
            cooking -= 1

    monkeypatch.setattr(payment_company, "charge", charge)
    monkeypatch.setattr(kitchen, "cook_dish", cook)
    first = [place(client, customer, {1: 1}).json()["id"] for _ in range(4)]
    with ThreadPoolExecutor(2) as workers:
        first_batch = workers.submit(client.post, "/kitchen/cook", headers=staff)
        for _ in range(100):
            order = client.get(f"/orders/{first[0]}", headers=customer).json()
            if order["status"] != "placed":
                break
        assert order["status"] != "placed"
        second = [place(client, customer, {1: 1}).json()["id"] for _ in range(2)]
        second_batch = workers.submit(client.post, "/kitchen/cook", headers=staff)
        assert first_batch.result(timeout=10).json() == {"waiting": 4}
        assert second_batch.result(timeout=10).json() == {"waiting": 2}
    assert sorted(charges) == first + second
    assert peak == 2


def test_cancellation_and_claim_have_one_winner(client):
    customer = signup(client)
    staff = staff_headers(client)
    order_id = place(client, customer, {1: 1}).json()["id"]
    start = Barrier(2, timeout=10)

    def post(path, headers):
        start.wait()
        return client.post(path, headers=headers)

    with ThreadPoolExecutor(2) as workers:
        cancel = workers.submit(post, f"/orders/{order_id}/cancel", customer)
        cook = workers.submit(post, "/kitchen/cook", staff)
        cancel_result = cancel.result(timeout=10)
        cook_result = cook.result(timeout=10)

    status = client.get(f"/orders/{order_id}", headers=customer).json()["status"]
    assert (cancel_result.status_code, cook_result.json()["waiting"], status) in {
        (200, 0, "cancelled"), (409, 1, "delivered"),
    }
