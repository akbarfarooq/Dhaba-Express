<div align="center">

# Dhaba Express

An async Python restaurant-ordering system with SQLite persistence, secure accounts, concurrent kitchen processing, and weather-based delivery estimates.

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Version 0.1.0](https://img.shields.io/badge/version-0.1.0-blue?style=for-the-badge)](pyproject.toml)
[![Tests](https://img.shields.io/badge/tests-pytest-green?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Stars](https://img.shields.io/github/stars/akbarfarooq/Dhaba-Express?style=for-the-badge)](https://github.com/akbarfarooq/Dhaba-Express/stargazers)

</div>

## What is this?

Dhaba Express is a command-line order system for a small restaurant. Customers register and log in with Argon2-hashed passwords, browse a seeded menu, place orders, and track them through a persisted `placed → paid → cooked → delivered` lifecycle. Orders are processed concurrently with a two-stove limit, payment uses a 2-second timeout with retries, and delivery time is estimated from live Open-Meteo precipitation data. Staff can cancel unpaid orders, generate JSON sales reports, and use an additional FastAPI interface at `dhaba.api:app`.

## Features

- **SQLite persistence** — `@contextmanager` `connect()` commits on success, rolls back on error, and always closes the connection; all user values use parameterized SQL.
- **Secure accounts** — Argon2 password hashing, passwords of at least 8 characters, generic login failures, and a 1-minute lockout after five wrong passwords.
- **Concurrent kitchen** — `asyncio.TaskGroup` processes waiting orders in parallel while an `asyncio.Semaphore` caps cooking at two stoves; a failed payment marks only that order `failed`.
- **Resilient external services** — simulated payment provider with a 2-second timeout and up to three attempts; weather lookup returns 50 minutes when it rains, 30 minutes otherwise, and falls back to 30 minutes on any failure.
- **Staff operations** — `cook` and `report` require a `staff` or `owner` role; unpaid `placed` orders can be cancelled.
- **Multi-dish orders and recovery** — `place_multiple_dishes()` validates every line of a multi-dish order; `recover_interrupted_orders()` resumes interrupted `placed` and `paid` orders without duplicate payment.
- **Reporting and logging** — reports count revenue only from delivered orders and are written to `report.json`; rotating structured logs go to `dhaba.log`.

## Quick Start

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/akbarfarooq/Dhaba-Express.git
cd Dhaba-Express
uv sync
cp .env.example .env      # Windows PowerShell: copy .env.example .env
uv run main.py
```

`main.py` creates the SQLite tables and seeds the menu (`chai` Rs 80, `naan` Rs 40, `karahi` Rs 1200, `biryani` Rs 350) on startup. Type `help` for the command list and `quit` to exit.

To run the FastAPI interface instead:

```bash
uv run uvicorn dhaba.api:app --reload
```

Interactive docs are served at `http://127.0.0.1:8000/docs`.

### CLI Commands

| Command | Description |
|---------|-------------|
| `register <username>` | Create a customer account (prompts securely for a password) |
| `login <username>` | Log in (prompts securely for a password) |
| `menu` | Show dishes and prices |
| `order <dish> [quantity]` | Place an order for the logged-in user (quantity defaults to `1`, max `20`) |
| `my-orders` | List the logged-in user's orders and statuses |
| `cancel <order-id>` | Cancel an unpaid `placed` order |
| `cook` | Pay, cook, and deliver waiting orders (staff/owner only) |
| `report` | Print the sales summary and write `report.json` (staff/owner only) |
| `help` / `quit` | Show available commands / exit |

The payment provider is simulated (no real money moves), and weather data comes from [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0, free for non-commercial use).

### Configuration

Settings are loaded from `.env` by `dhaba/config.py`. Copy `.env.example` and adjust as needed; `.env` is gitignored.

| Variable | Default | Purpose |
|----------|---------|---------|
| `DB_PATH` | `dhaba.db` | SQLite database file |
| `LOG_FILE` | `dhaba.log` | Rotating log file |
| `WEATHER_URL` | `https://api.open-meteo.com/v1/forecast` | Weather API endpoint |
| `STOVES` | `2` | Maximum concurrent cooking tasks |
| `PAYMENT_TIMEOUT` | `2` | Payment timeout in seconds |

### Tests

```bash
uv run pytest                              # all 52 test cases across 9 modules
uv run pytest -v                           # show each test as it runs
uv run pytest tests/test_1_database.py -x  # one milestone, stop at first failure
```

Each test gets an isolated temporary database through the `fresh_database` fixture in `tests/conftest.py`.

## Project Structure

```text
Dhaba-Express/
├── dhaba/
│   ├── __init__.py
│   ├── accounts.py      # registration, Argon2 hashing, login lockout
│   ├── api.py           # FastAPI routes and exception handlers
│   ├── app.py           # CLI command handlers and session dispatcher
│   ├── config.py        # environment-backed settings
│   ├── database.py      # connect(), schema, menu seed, FastAPI dependency
│   ├── decorators.py    # @command, @async_timer, @retry
│   ├── errors.py        # DhabaError exception hierarchy
│   ├── kitchen.py       # TaskGroup processing and stove semaphore
│   ├── logs.py          # rotating file logging setup
│   ├── models.py        # User, Dish, Order dataclasses
│   ├── orders.py        # menu, order placement, cancellation, recovery
│   ├── report.py        # report construction and JSON export
│   └── services.py      # simulated payment and weather lookup
├── docs/
│   └── Dhaba Express PRoject.pdf
├── specs/
│   ├── plan.md
│   ├── spec.md
│   ├── tasks.md
│   └── test-plan.md
├── tests/
│   ├── conftest.py
│   ├── test_1_database.py
│   ├── test_2_decorators.py
│   ├── test_3_accounts.py
│   ├── test_4_orders.py
│   ├── test_5_services.py
│   ├── test_6_kitchen.py
│   ├── test_7_app.py
│   ├── test_8_bonuses.py
│   └── test_9_schema.py
├── .env.example
├── .gitignore
├── AGENTS.md
├── main.py
├── pyproject.toml
├── README.md
└── uv.lock
```

Runtime files `.env`, `dhaba.db`, `dhaba.log`, and `report.json` are created locally and excluded from Git.

## Documentation

| Resource | Description |
|----------|-------------|
| [specs/spec.md](specs/spec.md) | Approved requirements, scope, acceptance criteria, and bonus features |
| [specs/plan.md](specs/plan.md) | Milestone-by-milestone implementation plan |
| [specs/tasks.md](specs/tasks.md) | Baseline, milestone, security, and submission checklists |
| [specs/test-plan.md](specs/test-plan.md) | Test-first sequence and coverage map |
| [AGENTS.md](AGENTS.md) | Spec-driven development workflow for this repository |
| [docs/Dhaba Express PRoject.pdf](docs/Dhaba%20Express%20PRoject.pdf) | Original project brief |

## Contributing

Follow the spec-driven workflow in [AGENTS.md](AGENTS.md): update the relevant specification in `specs/` before changing behavior, add focused tests, and verify with `uv run pytest` before opening a pull request. Do not commit `.env` or other secrets.

<a href="https://github.com/akbarfarooq/Dhaba-Express/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=akbarfarooq/Dhaba-Express" alt="Contributors" />
</a>

## License

No license file is included in this repository. Contact the repository owner for usage terms.

---

<div align="center">

[![Star History Chart](https://api.star-history.com/svg?repos=akbarfarooq/Dhaba-Express&type=Date)](https://star-history.com/#akbarfarooq/Dhaba-Express&Date)

</div>
