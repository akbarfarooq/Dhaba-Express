import asyncio
import json
from datetime import UTC
from time import monotonic

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import text
from sqlmodel import Session, select

from app.config import get_settings
from app.database import SQLITE, engine
from app.models import ChatMessage, Order
from app.security import user_for_token

router = APIRouter()


def chat_user(order_id: int, token: str) -> str:
    with Session(engine) as session:
        user = user_for_token(session, token)
        order = session.get(Order, order_id)
        if order is None or (order.user_id != user.id and user.role != "staff"):
            raise HTTPException(404)
        return user.username


def save_message(order_id: int, author: str, message: str) -> None:
    with Session(engine) as session:
        if not SQLITE:
            session.execute(text("SELECT id FROM \"order\" WHERE id = :id FOR UPDATE"), {"id": order_id})
        session.add(ChatMessage(order_id=order_id, author=author, text=message))
        session.commit()


def read_messages(order_id: int, cursor: int) -> list[dict]:
    with Session(engine) as session:
        messages = session.exec(select(ChatMessage).where(
            ChatMessage.order_id == order_id, ChatMessage.id > cursor,
        ).order_by(ChatMessage.id).limit(100))
        return [
            {"id": row.id, "author": row.author, "text": row.text, "created_at": row.created_at.replace(tzinfo=UTC).isoformat()}
            for row in messages
        ]


def message_object(raw: str) -> dict:
    if len(raw) > 8192:
        raise ValueError("Message too large")
    body = json.loads(raw)
    if not isinstance(body, dict):
        raise ValueError("Expected an object")
    return body


@router.websocket("/orders/{order_id}/chat")
async def order_chat(socket: WebSocket, order_id: int) -> None:
    settings = get_settings()
    origin = socket.headers.get("origin")
    scheme = "https" if socket.url.scheme == "wss" else "http"
    if origin and origin not in [f"{scheme}://{socket.url.netloc}", *settings.origins]:
        await socket.close(code=1008)
        return

    await socket.accept()
    try:
        body = message_object(await asyncio.wait_for(socket.receive_text(), timeout=5))
        token = body.get("token")
        cursor = body.get("last_seen_id", 0)
        if not isinstance(token, str) or type(cursor) is not int or not 0 <= cursor < 2**31:
            raise ValueError("Invalid credentials or cursor")
        author = await asyncio.to_thread(chat_user, order_id, token)
        deadline = monotonic() + settings.events_max_seconds
        while monotonic() < deadline:
            for message in await asyncio.to_thread(read_messages, order_id, cursor):
                await socket.send_json(message)
                cursor = message["id"]
            try:
                raw = await asyncio.wait_for(socket.receive_text(), timeout=settings.poll_seconds)
            except TimeoutError:
                continue
            await asyncio.to_thread(chat_user, order_id, token)
            message = message_object(raw).get("text")
            if not isinstance(message, str) or not 1 <= len(message.strip()) <= 1000:
                await socket.send_json({"error": "Enter a message between 1 and 1000 characters"})
                continue
            await asyncio.to_thread(save_message, order_id, author, message.strip())
        await socket.close(code=1000)
    except WebSocketDisconnect:
        return
    except (ValueError, TimeoutError, HTTPException, KeyError):
        await socket.close(code=1008)
