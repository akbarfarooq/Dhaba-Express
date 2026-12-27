# Dhaba Express Test-First Plan

## Core tests already supplied

- Database lifecycle: `tests/test_1_database.py`
- Decorators: `tests/test_2_decorators.py`
- Accounts: `tests/test_3_accounts.py`
- Menu and orders: `tests/test_4_orders.py`
- Payment and weather: `tests/test_5_services.py`
- Kitchen concurrency: `tests/test_6_kitchen.py`
- CLI and report: `tests/test_7_app.py`

## Bonus tests

- `tests/test_8_bonuses.py`: cancellation, staff authorization, lockout, multi-dish orders, recovery, and FastAPI
- `tests/test_9_schema.py`: SQLite schema requirements for bonus features

## Test-first sequence

1. Run each core test file before implementation; TODO methods should fail.
2. Run all supplied tests and record failures.
3. Implement milestone 1 and rerun only `test_1_database.py`.
4. Continue through milestones 2–7.
5. Implement bonus behavior only after all core milestones pass.
6. Run bonus tests in separate milestone groups.
7. Run the complete suite with `uv run pytest`.

## FastAPI dependency note

The starter kit does not declare FastAPI. FastAPI will be added to dependencies before FastAPI tests are implemented against the API module.
