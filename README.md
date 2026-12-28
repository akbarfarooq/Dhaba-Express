<div align="center">

# Dhaba Express

**Phase 1 · Command-line restaurant ordering**

An async Python application for taking orders, running a two-stove kitchen, and reporting sales.

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Version 0.1.0](https://img.shields.io/badge/version-0.1.0-blue?style=for-the-badge)](pyproject.toml)
[![Tests](https://img.shields.io/badge/tests-pytest-green?style=for-the-badge&logo=pytest&logoColor=white)](tests/)

</div>

## Phase 1 overview

Phase 1 establishes the restaurant's end-to-end order workflow. Customers create accounts, browse the menu, place orders, and check their status. Staff process waiting orders and export a sales summary. SQLite persists accounts, orders, and status changes across sessions.

- **Accounts and orders** use Argon2 password hashing, parameterized SQL, and a one-minute lockout after five incorrect passwords. Customers can cancel their own unpaid orders while they are still `placed`.
- **Kitchen processing** advances orders through `placed → paid → cooked → delivered`. An async task group processes orders concurrently, with two cooking slots by default. Simulated payments have a two-second timeout per attempt and up to three attempts. An exhausted payment marks only the affected order `failed`.
- **Delivery estimates** use Open-Meteo precipitation data for Karachi. The estimate is 50 minutes when it rains and 30 minutes otherwise. A failed weather lookup is logged and falls back to 30 minutes.
- **Sales reporting** writes order counts, status counts, revenue, and the best-selling dish to `report.json`. Revenue includes delivered orders only.

The Python modules also support validated multi-dish orders and explicit recovery of interrupted `placed` and `paid` orders. The CLI takes one dish per order, and recovery is available through `recover_interrupted_orders()`.

## Quick start

Use Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/akbarfarooq/Dhaba-Express.git
cd Dhaba-Express
uv sync
```

Copy the configuration template using the command for your shell.

| Shell | Command |
| --- | --- |
| PowerShell | `Copy-Item .env.example .env` |
| Bash | `cp .env.example .env` |

```bash
uv run main.py
```

The CLI initializes SQLite and seeds the menu on startup. Enter `help` to list commands or `quit` to exit.

### Try an order

| Enter at the prompt | What happens |
| --- | --- |
| `menu` | Lists dishes and prices in rupees. |
| `register sara` | Prompts for a password of at least eight characters and signs in the new customer. |
| `order chai 2` | Saves an order for two chais and returns its order ID and total. |
| `my-orders` | Lists the signed-in user's orders and their current statuses. |

Use `login <username>` to sign in to an existing account and `cancel <order-id>` to cancel an eligible order. Quantity defaults to `1` and must be between `1` and `20`.

### Process orders as staff

For a fresh local database, exit the CLI and run this command once to create a staff account. Enter a password when prompted.

```bash
uv run python -c "from getpass import getpass; from dhaba.accounts import register_staff; register_staff('staff-demo', getpass('Staff password: '))"
```

Restart with `uv run main.py`, then enter `login staff-demo`, `cook`, and `report`. The `cook` command processes waiting orders and prints the delivery estimate. The `report` command prints the sales summary and writes `report.json`. Both commands require the `staff` or `owner` role.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DB_PATH` | `dhaba.db` | SQLite database path |
| `LOG_FILE` | `dhaba.log` | Rotating application log path |
| `WEATHER_URL` | `https://api.open-meteo.com/v1/forecast` | Weather endpoint |
| `STOVES` | `2` | Maximum concurrent cooking tasks |
| `PAYMENT_TIMEOUT` | `2` | Payment timeout in seconds per attempt |

Git ignores the local `.env` and the default database, log, and report files.

## Optional FastAPI interface

Initialize the database with the CLI once, then run:

```bash
uv run uvicorn dhaba.api:app --reload
```

Open [the local API docs](http://127.0.0.1:8000/docs) to try `GET /menu` and `POST /register`. Use the CLI to place and process orders. The API's `POST /orders` route currently returns a login-required error.

## Tests

```bash
uv run pytest
uv run pytest tests/test_4_orders.py -x
```

The suite covers database transactions, accounts, validation, payment and weather failures, kitchen concurrency, reporting, CLI behavior, and Phase 1 extensions. Tests use isolated temporary databases.

## Project structure

```text
Dhaba-Express/
├── dhaba/            Application modules and FastAPI routes
├── docs/             Project briefs
├── specs/
│   └── phase-1/      Requirements, plan, tasks, and test plan
├── tests/            Core, extension, and schema tests
├── .env.example     Local configuration template
├── main.py          CLI entry point
├── pyproject.toml   Project metadata and dependencies
└── uv.lock          Dependency lockfile
```

## Phase 1 documentation

| Resource | Contents |
| --- | --- |
| [Project brief](docs/dhaba-express-v1.pdf) | Original assignment, seven milestones, and bonus ideas |
| [Specification](specs/phase-1/spec.md) | Requirements, scope, and acceptance criteria |
| [Implementation plan](specs/phase-1/plan.md) | Milestone sequence and verification steps |
| [Task checklist](specs/phase-1/tasks.md) | Implementation and submission checklist |
| [Test plan](specs/phase-1/test-plan.md) | Test coverage by milestone |

For changes to application behavior, follow the [repository workflow](AGENTS.md) and update the relevant specification before implementation.
