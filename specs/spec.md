# Dhaba Express Project Specification

## Status

Approved source of requirements: the supplied `Dhaba Express PRoject.pdf`.

## Problem and Intended Outcome

Build a complete command-line restaurant ordering system named **Dhaba Express**. Customers must be able to register and log in, view and order dishes, and have their orders paid, cooked, and delivered concurrently. The owner must be able to generate a sales report.

The system must use Python, FastAPI-compatible patterns, SQLite, async HTTP, secure password hashing, decorators, structured logging, and friendly error handling.

## Scope

### In Scope

- SQLite database setup and lifecycle management
- User registration and login
- Menu validation and order placement
- Order status persistence
- Payment processing with timeout and retry behavior
- Live weather lookup with a safe fallback
- Concurrent order processing with a two-stove limit
- Sales reporting as a display value and JSON file
- Command-line commands and friendly errors
- 35 supplied tests, one test file per milestone and an overall test run
- All six bonus features, each with focused tests

### Out of Scope

- Implementing a web UI or server by default
- Real payment credentials or a live payment account
- Real rider dispatch or physical cooking
- Email, SMS, or push notifications
- Multiple simultaneous concurrent users in a graphical interface
- Replacing the CLI with FastAPI; FastAPI is an additional interface

## Technology and Project Files

The delivered project uses or implements these files:

- `config`: application settings
- `logs`: logging configuration
- `errors`: domain exceptions
- `models`: data models
- `database.py`: SQLite connection context management
- `decorators.py`: command registration, async timing, and retry decorators
- `accounts.py`: registration and login
- `orders.py`: menu and order operations
- `services.py`: payment and weather integrations
- `kitchen.py`: concurrent order processing
- `report.py`: report construction and JSON export
- `app.py`: command dispatch and session behavior
- `main.py`: command-line entry point
- `.env.example`: environment variable template
- `.env`: local environment configuration, never committed

## Functional Requirements

### 1. Database

- Open SQLite using the configured database path.
- The database connection must use `sqlite3.Row` where appropriate.
- Commit all changes when operations succeed.
- Roll back the current change when an exception occurs.
- Always close the database connection, including on success and failure.
- Implement database access using a `@contextmanager`-based `connect()` function.

### 2. User Accounts

- A customer can register with a username and password.
- Refuse passwords shorter than 8 characters.
- Store Argon2 password hashes, never plaintext passwords.
- Reject an already-used username with `UsernameTaken`.
- Login must find a user and verify their password.
- Use the same generic login failure message for an unknown username and an incorrect password so account existence is not disclosed.
- Parameterized SQL must be used for username lookups and account writes.

### 3. Menu and Orders

- The menu must return dishes keyed by dish name.
- An unknown dish must raise `BadOrder` with:
  - `We do not sell <dish>`
- Quantity must be an integer from 1 through 20 inclusive.
- Invalid quantity must raise `BadOrder` with:
  - `Quantity must be from 1 to 20`
- Before saving, place_order must validate the dish and quantity.
- Calculate order total as dish price multiplied by quantity.
- Save the order's user, dish, quantity, and total.
- Return the created order with its database ID.
- `orders_of()` must return only orders belonging to the requested user.
- `all_orders()` must use a generator and yield each order.

### 4. Order Lifecycle

Every order must persist status changes in this sequence:

1. `placed`: the customer order was checked and saved
2. `paid`: the payment company accepted the payment
3. `cooked`: a stove completed the dish
4. `delivered`: the order was completed and counts toward revenue

Payment failure must set only that order to `failed` and must not stop processing other orders.

Allowed transition behavior:

- A placed order is sent to payment.
- A payment success updates the order to `paid`.
- A payment failure updates the order to `failed` after retries are exhausted.
- Cooking waits for an available stove.
- A cooked order updates to `cooked`.
- A delivered order updates to `delivered`.

### 5. Payment and Timeout Behavior

- Payment calls must have a maximum of 2 seconds.
- Timeout or connection failures must raise `PaymentFailed`.
- The `take_payment()` operation must retry up to three times total.
- Each order must be handled independently; one failed payment must not cancel waiting orders.

### 6. Weather and Delivery Time

- Use an HTTP client to request live weather data.
- Precipitation/rain above 0 means a 50-minute delivery estimate.
- No rain or non-rain conditions mean a 30-minute delivery estimate.
- Any weather API problem must log a warning.
- The weather failure fallback must be 30 minutes.
- Weather lookup failure must never stop payment, cooking, delivery, or reporting.

### 7. Kitchen Processing

- Find all orders whose persisted status is `placed`.
- Process the waiting orders concurrently.
- Allow only two orders to cook at once using an async semaphore.
- Save every status transition after it occurs.
- Use `asyncio.TaskGroup` for concurrent processing.
- Look up weather in parallel with order processing where possible.
- Return the waiting orders and the delivery minutes result.

### 8. Report

- Count revenue only for `delivered` orders.
- Build a report containing:
  - Total number of orders
  - Counts by status
  - Revenue from delivered orders
  - Best-selling dish
- Save the report to a JSON file.
- Keep an in-memory return value suitable for display.
- Report must not depend on payment or cooking success for already delivered orders.

### 9. CLI Commands

Implement and register these commands:

- `register <username>`
- `login <username>`
- `order <dish> [quantity]`
- `my-orders`
- `cook`
- `report`
- `help`

Command behavior:

- `register` asks for a password securely and confirms success.
- `login` asks for a password securely and reports success or a generic failure.
- `order` requires login.
- `order` defaults quantity to `1`.
- `order` rejects non-numeric quantity with a friendly `BadOrder` message.
- `my-orders` requires login and shows only the current user's orders.
- `cook` requires staff or owner authorization if the selected authorization bonus is implemented.
- `report` requires staff or owner authorization if the selected authorization bonus is implemented.
- Unknown commands or bad input must produce friendly messages and must not crash the application.
- A full order journey must be runnable from `uv run main.py`.

## Decorators

### `@command("name")`

- Register an async command function under the supplied name.
- The command registry must be reusable by the application dispatcher.

### `@async_timer`

- Measure the runtime of async functions.
- Preserve function metadata using `functools.wraps`.
- Wait for async completion using `await`.

### `@retry(times, on)`

- Accept the retry count and exception type(s).
- Retry only matching failures.
- Preserve function metadata.
- Return the function result on success.
- Log retry failures as useful progress information.
- Raise the original/last failure after the final attempt.

## Error Handling and Logging

- Domain exceptions must inherit from `DhabaError` or an appropriate existing exception hierarchy.
- Convert `DhabaError` into friendly command-line messages.
- Unexpected external failures must not silently stop the whole system.
- Payment timeout and weather failures must be logged or handled as specified.
- Password verification failures must not reveal usernames or distinguish account existence.
- `.env` must not contain a hard-coded secret in source control and must not be committed.
- SQL identifiers and values must be protected using parameterized queries (`?`) rather than string interpolation.

## Security

- Passwords must be hashed with Argon2; never store plaintext passwords.
- Database queries must use placeholders for user-controlled values.
- API keys and environment-specific configuration must come from `.env` or environment variables.
- `.env` must be excluded from Git.
- Secrets must not appear in logs.
- Login failures must use a single generic message.

## Acceptance Criteria

### Database

- `uv run pytest tests/test_1_database.py -x` passes.
- A successful context exits commits the database.
- An exception exits rolls back the database.
- Closing the connection is verified on success and error paths.

### Decorators

- `uv run pytest tests/test_2_decorators.py -x` passes.
- Commands are discoverable by registered name.
- Async timing wraps and preserves async behavior.
- Retry stops on success and raises after all attempts fail.

### Accounts

- `uv run pytest tests/test_3_accounts.py -x` passes.
- Password shorter than 8 characters is rejected.
- Password is stored only as a hash.
- Duplicate username raises `UsernameTaken`.
- Unknown or invalid login raises the same `LoginFailed` result.

### Orders

- `uv run pytest tests/test_4_orders.py -x` passes.
- Unknown dish and invalid quantity raise the specified `BadOrder` messages.
- Order total equals unit price multiplied by quantity.
- Only the owning user is returned by `orders_of()`.
- `all_orders()` yields one order at a time.

### Payment and Weather

- `uv run pytest tests/test_5_services.py -x` passes.
- Payment times out within 2 seconds.
- Timeout or connection failure raises `PaymentFailed`.
- Retry performs at most three total attempts.
- Rain makes delivery 50 minutes.
- Any weather failure returns 30 minutes and logs a warning.

### Kitchen

- `uv run pytest tests/test_6_kitchen.py -x` passes.
- Waiting orders are processed concurrently.
- At most two cooking tasks hold the stove semaphore concurrently.
- Status changes are paid, cooked, and delivered in sequence.
- One payment failure sets one order to failed without stopping others.

### Complete CLI

- `uv run pytest tests/test_7_report.py -x` passes if included in the starter kit.
- `uv run pytest` passes all 35 supplied tests.
- `uv run main.py` starts successfully.
- A full sequence of register, login, order, cook, and report works end to end.
- Invalid input is handled without a crash.
- Report revenue is based only on delivered orders.
- Report JSON is written successfully.

## Milestones

### Milestone 1: Database

Set up the database context manager and verify `tests/test_1_database.py`.

### Milestone 2: Decorators

Implement command registration, async timing, and retry decorators. Verify `tests/test_2_decorators.py`.

### Milestone 3: Accounts

Implement secure registration and login. Verify `tests/test_3_accounts.py`.

### Milestone 4: Menu and Orders

Implement menu validation, order placement, and order queries. Verify `tests/test_4_orders.py`.

### Milestone 5: Payment and Weather

Implement timeout, retries, weather lookup, and fallback. Verify `tests/test_5_services.py`.

### Milestone 6: Kitchen

Implement TaskGroup concurrency and the two-stove semaphore. Verify `tests/test_6_kitchen.py`.

### Milestone 7: Reports and Commands

Connect reports and commands to the application. Verify all tests and run the application from `main.py`.

## Verification

- Run one milestone at a time:

  ```bash
  uv run pytest tests/test_<milestone>_*.py -x
  ```

- Stop at the first failing assertion using `-x`.
- Run the full suite at completion:

  ```bash
  uv run pytest
  ```

- Perform a manual end-to-end smoke test using `uv run main.py`.
- Confirm no `.env` file is included in the GitHub submission.

## Submission Requirements

- Submit a GitHub repository link.
- Add a README with setup and run instructions.
- Include a short video or screenshots showing one complete order.
- Ensure `uv sync`, `.env` setup, tests, and application startup are documented.
- Ensure all 35 tests pass.

## Grading Requirements

- **35 marks:** 35 tests pass and the program runs from start to finish.
- **20 marks:** async behavior, two-stove limit, timeouts, and retries work.
- **15 marks:** wrong input does not crash the program and a useful log file exists.
- **15 marks:** password hashing, parameterized SQL, and secret/log security.
- **15 marks:** student can explain any selected function.

## Bonus Features

The following six features are in scope as an agreed project extension. The CLI remains available, and FastAPI is added as an additional interface rather than replacing the CLI.

1. **Cancel an unpaid order**
   - Allow cancellation only when status is `placed` and not yet paid.
   - Refuse cancellation for paid, cooked, delivered, or already failed/canceled orders.
   - Add a focused cancellation test.

2. **Staff account**
   - Add a staff role or account type.
   - Restrict `cook` and `report` commands to staff/owner roles.
   - Reject unauthorized users and add a focused test.

3. **Account lockout**
   - Lock an account for one minute after five wrong passwords.
   - Return a generic lockout or login failure response rather than leaking account state unnecessarily.
   - Add a focused lockout test.

4. **Multiple dishes in one order**
   - Allow one order to contain several dish lines.
   - Validate every dish and quantity.
   - Calculate the total from all menu lines and add a focused test.

5. **Resume interrupted orders**
   - On restart, recover orders stopped after `placed` or `paid`.
   - Continue only safe, deterministic transitions.
   - Prevent duplicate payments or duplicate cooking where practical.
   - Add a focused recovery test.

6. **FastAPI conversion**
   - Convert command decorators to FastAPI routes.
   - Convert dataclasses to Pydantic models.
   - Use `connect()` as a FastAPI dependency with yield.
   - Convert domain errors to exception handlers.
   - Add API-focused tests.

## Bonus Acceptance Rule

All six bonus implementations are complete only when:

- Cancellation works only for unpaid `placed` orders.
- Staff/owner authorization protects cook and report operations.
- Five wrong passwords lock an account for one minute.
- One order can contain multiple validated dish lines.
- Interrupted `placed` or `paid` orders recover safely on restart.
- FastAPI provides routes alongside the existing CLI without changing core CLI behavior.
- Each bonus has its own focused passing test.
- Existing behavior and the 35 core tests remain intact.

## Explicit Unresolved Decisions

- The starter kit's exact report-test file name and report JSON path should follow the starter kit conventions. The PDF does not provide a precise filename for the JSON report.
- The starter kit's exact menu dish names and prices should come from the supplied starter kit or tests, not from guesses.
- Staff/owner role names and authorization model must follow the starter kit or tests if they are supplied. No role convention is currently defined by the PDF.
