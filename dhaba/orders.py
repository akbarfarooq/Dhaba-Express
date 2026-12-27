"""Read the menu, place orders and change their status."""
import logging
from collections.abc import Iterator

from dhaba.database import connect
from dhaba.errors import BadOrder
from dhaba.models import Dish, Order, User

logger = logging.getLogger(__name__)


def get_menu() -> dict[str, Dish]:
    with connect() as db:
        rows = db.execute("SELECT name, price, cook_seconds FROM menu").fetchall()
    return {
        row["name"]: Dish(row["name"], row["price"], row["cook_seconds"])
        for row in rows
    }


def place_order(user: User, dish_name: str, quantity: int = 1) -> Order:
    menu = get_menu()
    if dish_name not in menu:
        raise BadOrder(f"We do not sell {dish_name}")
    if not isinstance(quantity, int) or not 1 <= quantity <= 20:
        raise BadOrder("Quantity must be from 1 to 20")

    total = menu[dish_name].price * quantity
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO orders (user_id, dish, quantity, total) VALUES (?, ?, ?, ?)",
            (user.id, dish_name, quantity, total),
        )
        order_id = cursor.lastrowid

    logger.info("Placed order %d for %s", order_id, dish_name)
    return Order(order_id, user.id, dish_name, quantity, total)


def orders_of(user: User) -> list[Order]:
    """Only this user's orders. Never show someone else's."""
    with connect() as db:
        rows = db.execute(
            "SELECT id, user_id, dish, quantity, total, status "
            "FROM orders WHERE user_id = ? ORDER BY id",
            (user.id,),
        ).fetchall()
    return [_order_from_row(row) for row in rows]


def orders_with_status(status: str) -> list[Order]:
    with connect() as db:
        rows = db.execute(
            "SELECT id, user_id, dish, quantity, total, status "
            "FROM orders WHERE status = ? ORDER BY id",
            (status,),
        ).fetchall()
    return [_order_from_row(row) for row in rows]


def set_status(order: Order, status: str) -> None:
    with connect() as db:
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order.id))
    order.status = status
    logger.info("Order %d status: %s", order.id, status)


def all_orders() -> Iterator[Order]:
    """Give one order at a time, so a big table does not fill the memory."""
    with connect() as db:
        cursor = db.execute(
            "SELECT id, user_id, dish, quantity, total, status FROM orders ORDER BY id"
        )
        for row in cursor:
            yield _order_from_row(row)


def cancel_order(order: Order) -> bool:
    if order.status != "placed":
        raise BadOrder("Only placed orders can be cancelled")

    set_status(order, "cancelled")
    return True


def place_multiple_dishes(user: User, items: dict[str, int]) -> Order:
    if not items:
        raise BadOrder("An order must contain at least one dish")

    menu = get_menu()
    order_lines = []
    total = 0
    quantity = 0

    for dish_name, dish_quantity in items.items():
        if dish_name not in menu:
            raise BadOrder(f"We do not sell {dish_name}")
        if not isinstance(dish_quantity, int) or not 1 <= dish_quantity <= 20:
            raise BadOrder("Quantity must be from 1 to 20")

        line_total = menu[dish_name].price * dish_quantity
        order_lines.append((dish_name, dish_quantity, line_total))
        total += line_total
        quantity += dish_quantity

    with connect() as db:
        first_dish = order_lines[0][0]
        cursor = db.execute(
            "INSERT INTO orders (user_id, dish, quantity, total) VALUES (?, ?, ?, ?)",
            (user.id, first_dish, quantity, total),
        )
        order_id = cursor.lastrowid
        db.executemany(
            "INSERT INTO order_items (order_id, dish, quantity, total) VALUES (?, ?, ?, ?)",
            [(order_id, dish, line_quantity, line_total)
             for dish, line_quantity, line_total in order_lines],
        )

    order = Order(order_id, user.id, first_dish, quantity, total)
    order.items = [
        {"dish": dish, "quantity": line_quantity, "total": line_total}
        for dish, line_quantity, line_total in order_lines
    ]
    return order


async def recover_interrupted_orders() -> list[Order]:
    placed = orders_with_status("placed")
    paid = orders_with_status("paid")
    recovered = placed + paid

    with connect() as db:
        for order in placed:
            db.execute(
                "UPDATE orders SET status = 'placed' WHERE id = ?",
                (order.id,),
            )

    return recovered


def _order_from_row(row) -> Order:
    return Order(
        row["id"],
        row["user_id"],
        row["dish"],
        row["quantity"],
        row["total"],
        row["status"],
    )
