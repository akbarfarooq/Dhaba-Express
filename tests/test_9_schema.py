import pytest

from dhaba.database import connect


def test_users_table_supports_roles():
    with connect() as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(users)")}

    assert "role" in columns


def test_orders_support_status_cancelled():
    with connect() as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(orders)")}

    assert "status" in columns


def test_multi_dish_schema_is_present():
    with connect() as db:
        tables = {
            row[0]
            for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

    assert "order_items" in tables


def test_account_lockout_columns_exist():
    with connect() as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(users)")}

    assert "failed_password_attempts" in columns
    assert "locked_until" in columns
