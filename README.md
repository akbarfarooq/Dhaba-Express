# Dhaba Express

An order system for a small restaurant: accounts, menu, orders, payments, a
kitchen with a limited number of stoves, delivery time from live weather, and
a sales report.

## Run it

```
uv sync
cp .env.example .env      # Windows: copy .env.example .env
uv run main.py
```

## Test it

```
uv run pytest                              # everything
uv run pytest tests/test_1_database.py     # one milestone
```

## Bonus features

- Cancel placed orders with `cancel <order-id>`.
- Staff accounts can use `cook` and `report`; customer accounts cannot.
- Accounts lock for one minute after five wrong passwords.
- Use `place_multiple_dishes()` in Python to create one order with several dishes.
- Interrupted placed and paid orders can be recovered through `recover_interrupted_orders()`.
- FastAPI is available at `dhaba.api:app`, including `/menu`, `/register`, and `/orders`.

Run the API with:

```
uv run uvicorn dhaba.api:app --reload
```

Needs Python 3.11 or newer. Weather data: Open-Meteo.com (CC BY 4.0), free for
non-commercial use. The payment company is pretend: no real money moves.
