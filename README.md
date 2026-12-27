# Dhaba Express

A command-line restaurant ordering system for customer registration, ordering, payment, kitchen processing, delivery status, and sales reporting.

## What is this?

Dhaba Express is a Python application designed around a complete restaurant order journey. Customers can create accounts, log in, place orders, and view their own orders. The system processes unpaid orders with retries and timeouts, limits concurrent cooking to two stoves, updates order statuses, estimates delivery time from live weather data, and generates sales reports.

The project uses SQLite for persistence, Argon2 password hashing, asynchronous HTTP and task processing, structured logging, decorators, and friendly command-line error handling.

## Features

- Secure customer registration and login
- Passwords stored only as Argon2 hashes
- Parameterized SQLite queries and managed database connections
- Menu validation and quantity limits from 1 to 20
- Order ownership and order history
- Independent payment processing with a 2-second timeout and up to three attempts
- Live weather lookup with a 30-minute fallback
- Concurrent kitchen processing with a maximum of two active stoves
- Persisted order lifecycle: `placed`, `paid`, `cooked`, `delivered`, or `failed`
- Sales totals, status counts, and best-selling dish reporting
- JSON report export and command-line report display
- Command decorators for registration, async timing, and retry behavior
- Friendly handling of unknown commands and invalid input

## CLI Commands

| Command | Description |
|---|---|
| `register <username>` | Register a customer account and enter a password securely |
| `login <username>` | Authenticate a customer account |
| `order <dish> [quantity]` | Place an order for a dish; quantity defaults to `1` |
| `my-orders` | Display orders belonging to the logged-in customer |
| `cook` | Process waiting orders through payment and cooking |
| `report` | Display the sales report and write the JSON report |
| `help` | Display available commands |

## Quick Start

The project specification requires Python and `uv`.

```bash
uv sync
uv run pytest
uv run main.py
```

Create a local `.env` file for environment-specific settings and API keys. Do not commit `.env` or add secrets to source code or logs.

Example environment setup:

```bash
cp .env.example .env
```

## Project Files

```text
Dhaba Express/
├── Dhaba Express PRoject.pdf
├── AGENTS.md
├── README.md
└── specs/
    └── spec.md
```

The implementation files and starter test suite are to be added according to the specification.

## Verification

Run the complete test suite:

```bash
uv run pytest
```

Run one milestone test file at a time while implementing:

```bash
uv run pytest tests/test_<milestone>_*.py -x
```

The accepted implementation is expected to pass all 35 supplied tests and start with:

```bash
uv run main.py
```

A complete manual journey should cover registration, login, ordering, cooking, and reporting.

## Documentation

| Resource | Description |
|---|---|
| [Project specification](specs/spec.md) | Approved requirements, acceptance criteria, milestones, security rules, and bonus options |
| [Dhaba Express PRoject.pdf](Dhaba%20Express%20PRoject.pdf) | Supplied project brief |
| [Development instructions](AGENTS.md) | Specification-driven implementation workflow |
