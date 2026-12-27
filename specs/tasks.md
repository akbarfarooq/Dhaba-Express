# Dhaba Express Task List

## Baseline

- [ ] Inspect starter-kit files and package configuration.
- [ ] Read `config`, `logs`, `errors`, and `models` first.
- [ ] Read `.env.example` and identify required environment variables.
- [ ] Run `uv sync`.
- [ ] Copy `.env.example` to `.env` locally.
- [ ] Verify `.env` is excluded from Git.
- [ ] Inspect every supplied test file and note exact public signatures.
- [ ] Run the baseline test suite to identify starting failures.

## Milestone 1: Database

- [ ] Implement `connect()` in `database.py`.
- [ ] Open SQLite with `config.DB_PATH`.
- [ ] Set `sqlite3.Row` where the starter kit expects it.
- [ ] Commit on normal context exit.
- [ ] Roll back on exception.
- [ ] Close the connection in `finally`.
- [ ] Re-raise exceptions from the context manager.
- [ ] Run `uv run pytest tests/test_1_database.py -x`.
- [ ] Fix database failures and rerun the milestone test file.

## Milestone 2: Decorators

- [ ] Implement `@command("name")` registration.
- [ ] Create or update the command registry used by the dispatcher.
- [ ] Implement `@async_timer` for async functions.
- [ ] Preserve function metadata with `functools.wraps`.
- [ ] Implement `@retry(times, on)` for async functions.
- [ ] Retry only matching exceptions.
- [ ] Log each retry and final failure appropriately.
- [ ] Re-raise after the final attempt.
- [ ] Run `uv run pytest tests/test_2_decorators.py -x`.
- [ ] Fix decorator failures and rerun the milestone test file.

## Milestone 3: Accounts

- [ ] Implement password length validation.
- [ ] Reject passwords shorter than 8 characters.
- [ ] Hash passwords with Argon2.
- [ ] Never insert plaintext passwords.
- [ ] Use parameterized SQL for username lookup.
- [ ] Raise `UsernameTaken` for duplicate usernames.
- [ ] Implement login lookup by username.
- [ ] Verify Argon2 password hashes.
- [ ] Use `LoginFailed` for unknown usernames and password mismatch.
- [ ] Keep login failures indistinguishable to the caller.
- [ ] Run `uv run pytest tests/test_3_accounts.py -x`.
- [ ] Fix account failures and rerun the milestone test file.

## Milestone 4: Menu and Orders

- [ ] Implement or verify `get_menu()`.
- [ ] Raise `BadOrder("We do not sell <dish>")` for unknown dishes.
- [ ] Validate quantity as an integer from 1 through 20.
- [ ] Raise `BadOrder("Quantity must be from 1 to 20")` for invalid quantity.
- [ ] Calculate total as menu price multiplied by quantity.
- [ ] Insert orders using parameterized SQL.
- [ ] Return the created order including `id`.
- [ ] Implement `orders_of()` for only the requested user's orders.
- [ ] Implement `all_orders()` using `yield`.
- [ ] Run `uv run pytest tests/test_4_orders.py -x`.
- [ ] Fix order failures and rerun the milestone test file.

## Milestone 5: Payment and Weather

- [ ] Implement payment with an async 2-second timeout.
- [ ] Catch timeout and connection failures appropriately.
- [ ] Raise `PaymentFailed` for payment failures.
- [ ] Apply three-attempt retry behavior.
- [ ] Use `@retry(times=3, on=PaymentFailed)` consistently.
- [ ] Implement weather lookup with the async HTTP client.
- [ ] Interpret precipitation/rain above zero as 50 minutes.
- [ ] Use 30 minutes for no rain.
- [ ] Catch every weather lookup failure.
- [ ] Log weather failure warnings without secrets.
- [ ] Return 30 minutes as the weather fallback.
- [ ] Run `uv run pytest tests/test_5_services.py -x`.
- [ ] Fix service failures and rerun the milestone test file.

## Milestone 6: Kitchen

- [ ] Implement `orders_with_status("placed")` or the starter-kit equivalent.
- [ ] Load the menu once for processing.
- [ ] Create a semaphore with `config.STOVES`.
- [ ] Use `asyncio.TaskGroup` for concurrent order processing.
- [ ] Create weather lookup concurrently with order tasks where supported.
- [ ] Implement payment as the first process step.
- [ ] Save `paid` after successful payment.
- [ ] Acquire a stove with `async with stoves`.
- [ ] Save `cooked` after cooking completes.
- [ ] Save `delivered` after cooking is complete.
- [ ] Save `failed` for a payment failure only on the affected order.
- [ ] Ensure other order tasks continue after an individual failure.
- [ ] Return waiting orders and delivery minutes.
- [ ] Run `uv run pytest tests/test_6_kitchen.py -x`.
- [ ] Fix kitchen failures and rerun the milestone test file.

## Milestone 7: Reports and CLI

- [ ] Implement report status counting.
- [ ] Count revenue only from delivered orders.
- [ ] Calculate the best-selling dish.
- [ ] Write report output to JSON.
- [ ] Register `order` command.
- [ ] Register `my-orders` command.
- [ ] Register `cook` command.
- [ ] Register `report` command.
- [ ] Register register/login/help commands as required by the starter kit.
- [ ] Require login for order and my-orders.
- [ ] Default order quantity to `1`.
- [ ] Reject non-numeric quantity with a friendly error.
- [ ] Dispatch commands by name.
- [ ] Translate `DhabaError` subclasses to friendly CLI messages.
- [ ] Prevent wrong input from crashing the application.
- [ ] Start the application from `main.py`.
- [ ] Run report/app milestone tests.
- [ ] Run `uv run pytest -x`.
- [ ] Fix the first remaining failure and rerun.
- [ ] Run `uv run pytest`.

## Security and Logging

- [ ] Confirm passwords are never stored in plaintext.
- [ ] Confirm all user values use SQL placeholders.
- [ ] Confirm no secrets appear in source or logs.
- [ ] Confirm `.env` is not in Git.
- [ ] Confirm login errors do not reveal account existence.
- [ ] Confirm weather failures create useful warnings.
- [ ] Confirm database and external-service failures are logged or surfaced appropriately.
- [ ] Review all user-visible messages for crashes and raw traceback leakage.

## Manual Verification

- [ ] Start with `uv run main.py`.
- [ ] Register a new customer.
- [ ] Log in successfully.
- [ ] Place one valid order.
- [ ] Place an order with unknown dish and verify a friendly message.
- [ ] Place an order with quantity outside 1–20 and verify a friendly message.
- [ ] Run `cook`.
- [ ] Verify waiting orders become delivered.
- [ ] Verify payment failure behavior for one order when testable.
- [ ] Run `report`.
- [ ] Verify revenue includes only delivered orders.
- [ ] Verify report JSON is created.
- [ ] Capture screenshots or record a short video.

## Bonus (Optional)

- [x] Implement cancellation for unpaid placed orders.
- [x] Add staff/owner roles and restrict cook/report access.
- [x] Implement one-minute account lockout after five wrong passwords.
- [x] Implement orders containing multiple validated dish lines.
- [x] Implement recovery for interrupted placed or paid orders.
- [x] Add FastAPI routes without replacing the CLI.
- [x] Use Pydantic models and database-yield dependencies in FastAPI.
- [x] Convert domain exceptions to FastAPI exception handlers.
- [x] Add a focused passing test for each bonus feature.
- [x] Run `uv run pytest` after bonus implementation.
- [x] Confirm the 35 core tests still pass.

## Submission

- [ ] Create or improve `README.md`.
- [ ] Document setup with `uv sync`.
- [ ] Document copying `.env.example` to `.env`.
- [ ] Document required environment variables without real secrets.
- [ ] Document tests and startup commands.
- [ ] Verify no `.env` file is committed.
- [ ] Prepare screenshots or a short video of one complete order.
- [ ] Push the project to GitHub.
- [ ] Submit the GitHub repository link.

## Definition of Done

- [ ] All 35 supplied tests pass.
- [ ] The application runs from start to finish.
- [ ] Concurrent processing uses a two-stove limit.
- [ ] Payment and weather failures are resilient.
- [ ] Wrong input gives friendly errors without crashes.
- [ ] Password and SQL security requirements are implemented.
- [ ] The JSON report is generated correctly.
- [ ] README and demo evidence are ready.
- [ ] A selected bonus is implemented and tested, if applicable.
