# Dhaba Express Implementation Plan

## Source of Truth

Follow `specs/spec.md`. If implementation reveals behavior not defined there, update the spec before changing the public behavior.

## Repository Baseline

Before coding:

1. Inspect the starter kit and actual file names.
2. Confirm Python and dependency versions.
3. Read `config`, `logs`, `errors`, `models`, and `.env.example` before implementation.
4. Run `uv sync` and copy `.env.example` to `.env` locally.
5. Inspect each test file to confirm exact signatures and starter-kit conventions.

Do not commit `.env` or secrets.

## Implementation Strategy

Build the project in milestone order. Complete each milestone, run its focused tests with `-x`, fix failures, and run broader verification before moving forward.

Reuse existing starter-kit patterns and public names instead of introducing alternative APIs. Keep changes focused and implement all six agreed bonus features after the core milestones.

## Milestone 1: Database Foundation

### Goal

Create a reliable SQLite connection context manager.

### Work

- Implement `connect()` in `database.py`.
- Open the configured database path.
- Set `sqlite3.Row` row factory.
- Commit on successful context exit.
- Roll back on exceptions.
- Close the connection in `finally`.
- Re-raise exceptions rather than hiding them.

### Verification

- Run `uv run pytest tests/test_1_database.py -x`.
- Run `uv run pytest tests/test_1_database.py`.
- Add or adjust only project tests where starter tests are incomplete; core starter tests are not to be rewritten merely to pass.

## Milestone 2: Decorators

### Goal

Provide reusable command, timing, and retry behavior.

### Work

- Implement `@command("name")` and a command registry.
- Implement `@async_timer` for async functions and preserve metadata.
- Implement `@retry(times, on)` for matching async exceptions.
- Return successful results immediately.
- Log retry attempts and re-raise after exhaustion.

### Verification

- Run `uv run pytest tests/test_2_decorators.py -x`.
- Run the milestone test file without `-x`.
- Confirm metadata and async behavior in tests.

## Milestone 3: Accounts

### Goal

Implement secure account registration and login.

### Work

- Read existing account models and exception definitions.
- Validate password length as at least 8 characters.
- Hash passwords using Argon2.
- Use parameterized SQL for user lookup and insertion.
- Detect duplicate usernames and raise `UsernameTaken`.
- Implement login lookup and password verification.
- Convert unknown username and password mismatch to `LoginFailed`.
- Preserve existing error messages and starter-kit conventions.

### Verification

- Run `uv run pytest tests/test_3_accounts.py -x`.
- Run the full milestone test file.
- Verify database state never contains plaintext passwords.

## Milestone 4: Menu and Orders

### Goal

Validate and persist orders safely.

### Work

- Use `get_menu()` as the source of truth.
- Reject unknown dishes with `BadOrder("We do not sell <dish>")`.
- Require integer quantities from 1 through 20.
- Calculate total from menu price and quantity.
- Insert only validated values through parameterized SQL.
- Return the created order including its database ID.
- Implement `orders_of()` as user-specific filtering.
- Implement `all_orders()` as a generator using `yield`.

### Verification

- Run `uv run pytest tests/test_4_orders.py -x`.
- Run the full milestone test file.
- Verify wrong dish, quantity boundaries, totals, ownership filtering, and yield behavior.

## Milestone 5: Payment and Weather

### Goal

Integrate external services safely and resiliently.

### Work

- Implement payment calls with an async 2-second timeout.
- Translate timeout and connection failures to `PaymentFailed`.
- Apply `@retry(times=3, on=PaymentFailed)` to payment execution.
- Implement weather lookup using `httpx` and a 5-second HTTP client timeout where appropriate.
- Interpret rain/precipitation above zero as 50 minutes.
- Use 30 minutes for no rain and for all weather failures.
- Log weather failures with useful warnings but no secrets.

### Verification

- Run `uv run pytest tests/test_5_services.py -x`.
- Run the full milestone test file.
- Verify timeout behavior, retry count, weather success, and fallback logging.

## Milestone 6: Kitchen

### Goal

Process many orders concurrently while limiting cooking to two stoves.

### Work

- Load every order with status `placed`.
- Load the menu once for shared process context.
- Create an async semaphore from the configured stove count.
- Use `asyncio.TaskGroup` to start order tasks.
- Implement `process_order()` lifecycle:
  1. Call payment.
  2. On success, save `paid`.
  3. Acquire a stove while retaining only the cooking critical section.
  4. Save `cooked` after cooking completes.
  5. Save `delivered`.
- On exhausted payment failure, save `failed` for that order only.
- Catch weather and payment behavior at the appropriate boundaries.
- Run weather lookup concurrently with order processing.

### Verification

- Run `uv run pytest tests/test_6_kitchen.py -x`.
- Run the full milestone test file.
- Verify concurrent execution and maximum two stove holders.
- Verify independent payment failures.

## Milestone 7: Reports and CLI

### Goal

Complete the command-line experience and report output.

### Work

- Implement `build_report()` using only delivered orders for revenue.
- Include order count, status counts, revenue, and best seller.
- Write a JSON report file using starter-kit conventions.
- Implement command handlers for register, login, order, my-orders, cook, report, and help.
- Require login for order and my-orders.
- Use `@command` registrations consistently.
- Dispatch command names and turn `DhabaError` into friendly messages.
- Start the application with `main.py`.
- Preserve no-crash behavior for malformed input.

### Verification

- Run all applicable report and app tests.
- Run `uv run pytest -x` to find the first remaining issue.
- Run `uv run pytest` to complete the 35-test suite.
- Manually run `uv run main.py` and exercise registration, login, order, cook, and report.

## Cross-Milestone Quality

- Run one focused test file at a time while changing a milestone.
- Fix only the failing behavior before broad cleanup.
- Preserve existing public signatures and starter code structure.
- Keep SQL parameterized.
- Keep secrets out of source and logs.
- Use domain exceptions for expected validation failures.
- Log only useful operational and warning information.

## Documentation

Before submission:

- Add README setup instructions.
- Document `uv sync`.
- Document `.env.example` copying and required variables.
- Document test commands.
- Document `uv run main.py` startup.
- Do not document or include real secrets.

## Optional Bonus

Choose one bonus before implementation; do not mix several unrelated designs.

Recommended implementation order:

1. Update `spec.md` or add a linked focused feature section.
2. Implement the smallest behavioral change.
3. Add one focused test for the bonus.
4. Run the focused bonus test.
5. Run `uv run pytest` to ensure core behavior remains passing.

## Final Acceptance Checks

- All 35 core tests pass.
- The application starts and executes from `main.py`.
- A customer can register, log in, place an order, process it, and generate a report.
- Incorrect input produces friendly messages instead of crashes.
- At most two orders cook concurrently.
- Payment timeout and weather failure do not stop the business.
- Database changes are committed or rolled back correctly.
- Passwords are hashed.
- SQL uses placeholders.
- `.env` is not in Git.
- Submission includes README and video/screenshots.
- All six bonus features have focused passing tests.
