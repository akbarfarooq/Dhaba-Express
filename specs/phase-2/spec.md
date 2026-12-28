# Dhaba Express Online — Phase 2 Specification

## Status and sources

The [Phase 2 brief](../../docs/dhaba-express-v2.pdf) and [Phase 2 tests](../../tests/phase-2-test/) define the seven core milestones. References below use the brief's printed slide numbers. Slides 49–55 cover teaching examples and the kitchen timer exercise. Slides 56–71 define the project, assessment, and extensions. Slide 72 is a reading list.

All seven core milestones, all five bonuses, and four “Make it real” extensions are in scope. Dish photos and order chat history must persist. Phase 2 uses the Vercel deployment path. Docker is outside the scope.

Phase 2 builds on the Phase 1 codebase. The completed Phase 1 branch remains the home for the [Phase 1 contract](../phase-1/spec.md), CLI, and regression suite. Phase 2 uses its own configured database. Keeping the Phase 1 CLI and API compatible on the Phase 2 branch, migrating existing Phase 1 data, and preserving Phase 1-only behaviors are outside this specification. The Phase 2 kit in this checkout includes config and tests. Application modules, helpers, and static assets referenced by the brief and absent from the checkout are Phase 2 deliverables.

## Purpose and scope

Bring Dhaba Express online with a FastAPI application and a same-origin HTML, CSS, and JavaScript web page. A customer can register, sign in, submit multiple dishes in one order, and see order status update live. Staff can sign in, start kitchen processing in the background, and view a sales report. The kitchen uses a simulated payment company, two stoves, and an Open-Meteo delivery estimate.

Deliver the five **Bonus ideas** and the selected deployment and architecture extensions from slide 71 together in Phase 2. The teaching examples and kitchen timer exercise are outside the project scope.

The supplied `pyproject.toml` specifies Python 3.12 or later and the FastAPI entry point `app.main:app`. The project layout uses `app/config.py`, `app/database.py`, and `app/main.py` for setup, `app/schemas.py` for public models, `app/security.py` for authentication, `app/services.py` and `app/kitchen.py` for processing, and five modules under `app/routers/` for menu, auth, orders, kitchen, and reports. Provide the table models, domain errors, logging, retry helper, simulated payment provider, and static assets in the Phase 2 layout. Reuse Phase 1 logic where it fits the Phase 2 contract.

## Public API

“Order owner” means the user who placed the specific order. Staff also have access to individual order resources. The configured staff account may have username `owner` and has role `staff`.

| Method and path | Access | Required result |
| --- | --- | --- |
| `GET /health` | Public | Return `200` with `status: "ok"` and the configured app name in `app`. |
| `GET /menu` | Public | List available dishes, sorted by name, with optional filters. |
| `GET /menu/{dish_id}` | Public | Return the available dish for a positive ID or `404` when missing or sold out. |
| `POST /auth/register` | Public | Return `201` with the new customer or `409` for a taken username. |
| `POST /auth/token` | Public | Return `200` with `access_token` and `token_type: "bearer"` or `401` for invalid credentials. |
| `GET /auth/me` | Signed-in user | Return the caller's public user representation. |
| `POST /orders` | Signed-in customer flow | Validate and create an order, returning `201`. An unauthenticated request returns `401`. |
| `GET /orders` | Signed-in customer flow | List the caller's orders, newest first, with pagination and optional status filtering. |
| `GET /orders/{order_id}` | Order owner or staff | Return the order or `404` when missing or inaccessible. |
| `POST /orders/{order_id}/cancel` | Order owner or staff | Return `200` with the order marked `cancelled`. Return `404` for missing or inaccessible orders or `409` when cancellation is too late. |
| `POST /kitchen/cook` | Staff | Return `202` with a `waiting` count after claiming the batch. Process the batch in the background. |
| `GET /orders/{order_id}/events` | Order owner or staff | Stream order status via server-sent events. Return `404` for missing or inaccessible orders. |
| `GET /reports/sales` | Staff | Return order count, counts by status, delivered revenue, and best seller. |

## Milestone 1 — Settings, database, and startup

Source slides 50, 58, 61–62.

- Use FastAPI, `pydantic-settings`, and SQLModel with SQLite for local development and the supplied tests. Use PostgreSQL for the Vercel deployment. Load settings from the environment and local `.env`. Document copying `.env.example` and generating a `SECRET_KEY`. Keep `.env` and secrets out of version control and logs.
- Cache the typed settings through `get_settings()`. Reject a short secret key and zero stoves. Phase 2 reads `APP_NAME`, `DATABASE_URL`, `SECRET_KEY`, `TOKEN_MINUTES`, `STAFF_USERNAME`, `STAFF_PASSWORD`, `STOVES`, `COOK_SECONDS`, `PAYMENT_TIMEOUT`, `PAYMENT_FAIL_RATE`, `PAYMENT_MAX_DELAY`, `CITY_LAT`, and `CITY_LON` from the environment template. Support `POLL_SECONDS` and `EVENTS_MAX_SECONDS` from the live-status test setup. The template sets `DATABASE_URL` to `sqlite:///./db/dhaba.db` and `TOKEN_MINUTES` to 30. The template's credentials are placeholders.
- On startup, initialize the database, create the SQLite parent directory when needed, create tables, seed the menu when the dish table is empty, and ensure the staff account from environment settings exists.
- Seed the IDs defined by the supplied menu tests.

  | ID | Dish | Seed facts covered by the tests |
  | --- | --- | --- |
  | 1 | Chai | Available, Rs 80 |
  | 2 | Naan | Available, at most Rs 200 |
  | 3 | Lassi | Available, at most Rs 200 |
  | 4 | Daal | Available, above Rs 200 |
  | 5 | Biryani | Available, above Rs 200 |
  | 6 | Seekh Kabab | Available, above Rs 200 |
  | 7 | Karahi | Available, Rs 1200, spicy |
  | 8 | Nihari | Sold out |

  Among the seven available dishes, exactly three are spicy.
- Supply database sessions through a yielding `get_session()` dependency, closing each session after use. Route dependencies include `SessionDep`, `CurrentUser`, `StaffUser`, and `WeatherClient` as applicable.
- Set a nonnegative numeric `X-Process-Time` response header through middleware. The domain error handler serializes errors as `{"detail": "<message>"}` with the appropriate HTTP status. Public `GET /health` returns `{"status": "ok", "app": "Dhaba Express Online"}` under the supplied settings.
- Provide the project web page and JavaScript. Mount static files at `/` after API routes so the site, API routes, and `/docs` remain reachable. The page calls the API on the same origin and sends its Bearer token on authenticated requests. The root page shows “Dhaba Express” and `/app.js` is reachable.

**Acceptance.** A clean configured environment starts with `uv run fastapi dev`, creates the database and seed records, and serves `/health` and `/docs`. Starting again against the same database does not duplicate the menu or staff account. The browser can open the static page and call the API on the same origin. Run `uv run pytest tests/phase-2-test/test_1_setup.py -x`.

## Milestone 2 — Pydantic schemas

Source slides 58 and 63.

- `UserCreate` trims whitespace and lowercases the username before pattern validation. The tests accept letters, digits, and underscores as in `sara_1` and reject spaces, punctuation such as `!`, and names of length 2 or 21. Phase 1 establishes the 8-character password minimum, and the Phase 2 test rejects 65 characters. Use an 8–64 character password range. `UserPublic` exposes only `id`, `username`, and `role`.
- `OrderCreate` requires `items` with 1–10 lines inclusive. Each `OrderItemIn` accepts a `dish_id` and integer `quantity` from 1 to 20 inclusive, defaulting to 1. Reject repeated `dish_id` values with a validation message containing “only once”. Trim `address` before checking its length of 10–200 characters. Optional `note` defaults to null and accepts a string up to 200 characters. Invalid bodies return `422`.
- `OrderPublic` serializes table objects with `id`, `status`, `total`, `address`, `note`, `delivery_minutes`, `created_at`, and `items`. Compute `item_count` as the sum of quantities. Omit `user_id`; expose `dish_id`, `dish_name`, `quantity`, `unit_price`, and `line_total` on each item.
- `StatusEvent` accepts only the seven recognized order statuses. `MenuFilter` rejects unknown query parameters.

**Acceptance.** Schema tests run without starting the app or opening a database. Accept one and ten distinct lines. Reject zero lines, eleven lines, and repeated dishes. Test trimmed address lengths of 9, 10, 200, and 201, and note lengths of 200 and 201. Verify unknown menu filters are rejected and a database-shaped order yields `item_count`. Run `uv run pytest tests/phase-2-test/test_2_schemas.py -x`.

## Milestone 3 — Menu

Source slides 51 and 64.

- `GET /menu` uses `MenuFilter` as a query model. Return only available dishes, sorted by name. Apply each supplied filter. `max_price` is positive and inclusive, `spicy` is boolean, and `search` matches dish names without regard to case. Invalid filters return `422`.
- `GET /menu/{dish_id}` requires an integer ID of at least 1. Return `422` for an invalid ID and `404` with `Dish not found` for missing or sold-out dishes. `DishPublic` exposes exactly `id`, `name`, `price`, and `spicy` on both core menu endpoints.

**Acceptance.** A caller without a token can browse the menu. A price equal to `max_price` qualifies. Combined filters narrow the results, no matches produce an empty list, and unavailable dishes stay out of the list. A nonpositive detail ID fails validation, and a missing valid ID returns `404`. Run `uv run pytest tests/phase-2-test/test_3_menu.py -x`.

## Milestone 4 — Accounts and authentication

Source slides 61, 62, 65, and 70.

- Use `pwdlib` with Argon2 to hash and verify passwords. Public registration returns `201` and the customer representation. A duplicate normalized username returns `409` with `Username already taken`. Keep password hashes out of public responses. Provision staff through the environment-backed startup flow.
- Authenticate with lowercase username lookup. Verify against `DUMMY_HASH` for an unknown username. Unknown username and wrong password both return `401` with `Incorrect username or password`.
- Use `OAuth2PasswordRequestForm` for the credential exchange and PyJWT with HS256 to sign access tokens using the configured secret. The JWT has a `sub` claim containing the username and an `exp` claim derived from `TOKEN_MINUTES`. Protected endpoints resolve the current user from a verified Bearer token. Missing, malformed, forged, or expired tokens return `401`.
- `GET /auth/me` identifies the signed-in caller. The staff dependency returns `403` for an authenticated customer trying to use a staff-only route.

**Acceptance.** A customer registers, receives a token through a form login, and can call `/auth/me` with it. A taken username returns `409`. Invalid credentials produce the same error for unknown and known usernames. Missing or tampered tokens fail on protected routes. A customer receives `403` on the kitchen and sales routes, while the configured staff account can use them. Run `uv run pytest tests/phase-2-test/test_4_auth.py -x`.

## Milestone 5 — Orders and cancellation

Source slides 59–60, 66, and 69.

- Load all requested dishes in one query. Reject any unknown or unavailable dish with `BadOrder` and HTTP `400` before saving an order. Use `We do not sell dish <id>` for an unknown dish and `<name> is sold out today` for an unavailable dish. Calculate all line subtotals and the order total from database prices. Ignore client-supplied prices and totals.
- Save the new order for the authenticated caller with its validated lines, address, optional note, calculated total, and initial status `placed`. Return `201` and the public order.
- List only the caller's orders, newest first, with `limit`, `offset`, and an optional `status` filter. The maximum limit is 50. Return `422` for a limit above 50 or an unrecognized status.
- Reuse the same ownership lookup for detail, cancellation, and live events. Require an order ID of at least 1. A missing order and an order belonging to someone else both return `404` with `Order not found` for a regular customer. Staff may access individual orders across customers.
- Change `placed` to `cancelled` on cancellation and return the updated order with `200`. A repeated cancellation or a cancellation after kitchen claim returns `409` with `Only placed orders can be cancelled`. Cancellation and claim must not both succeed for the same placed order.

**Acceptance.** An authenticated customer can create an order with multiple distinct valid lines. Changing the submitted price leaves the total based on the database. An invalid dish in any line leaves no order behind. Listing returns only the caller's matching orders in the required order, or an empty list. A second customer receives `404` for another customer's detail and cancellation. Verify successful cancellation while placed and `409` once claimed or already cancelled. Run `uv run pytest tests/phase-2-test/test_5_orders.py -x`.

## Milestone 6 — Payment, weather, and the kitchen

Source slides 58–59 and 67.

| Status | Meaning and next outcome |
| --- | --- |
| `placed` | The order is persisted and awaiting claim. It can become `paying` or `cancelled`. |
| `paying` | The kitchen has claimed the order. Payment success moves it to `paid`; exhausted payment attempts move it to `failed`. |
| `paid` | Payment succeeded. The order waits for a free stove. |
| `cooking` | A stove is processing the order. The next status is `delivered`. |
| `delivered` | The order is complete with its delivery estimate. This status counts toward sales revenue. |
| `failed` | Payment failed after the allowed attempts. Other orders continue. |
| `cancelled` | The order was cancelled while placed. |

- The cook route atomically claims waiting orders by changing `placed` to `paying` in one database command. It returns HTTP `202` and `{"waiting": <number claimed>}` without waiting for the batch to finish. An empty claim returns `waiting: 0` and schedules no task. Repeated or overlapping requests cannot claim or pay the same order twice.
- Process the claimed orders using FastAPI background tasks and an `asyncio.TaskGroup`, with at most two orders cooking at a time. Persist each status transition. Set `cooking` when a stove is acquired and record the delivery estimate when setting `delivered`.
- Use the simulated payment company. The default per-attempt timeout is two seconds and the test setup uses a shorter timeout. Retry at most three total attempts and raise `PaymentFailed` when they are exhausted. Handle that error inside the affected order task so the other orders continue.
- Use one shared `httpx2` client for weather over the app lifespan, closing it at shutdown. Request `current=rain` from Open-Meteo with configured coordinates, defaulting to latitude 24.86 and longitude 67.01. Return 50 minutes when `current.rain` is greater than zero and 30 minutes when it is zero or when the lookup, response status, or payload fails.

**Acceptance.** The cook response is available before payment and cooking complete. With no placed orders it returns zero. Overlapping requests never charge the same order twice, and no more than two orders cook simultaneously. A successful order follows every listed state in sequence. In a mixed batch, an order with exhausted attempts becomes `failed` while a successful order is delivered. Verify the payment timeout and retry limit and the rain, dry-weather, and failure estimates. Run `uv run pytest tests/phase-2-test/test_6_kitchen.py -x`.

## Milestone 7 — Live status, sales, and browser flow

Source slides 50, 57, 60, and 68–70.

- Authorize the caller before opening the SSE stream at `GET /orders/{order_id}/events`. Return `text/event-stream`, with JSON in SSE `data:` lines. Include `order_id`, `status`, and `delivery_minutes` in the event payload. Read persisted status with a fresh session for each lookup. Send the initial state, then emit each change without repeating unchanged states. Close after sending `delivered`, `failed`, or `cancelled`. A stream opened on a terminal order emits that state once and closes.
- Staff-only `GET /reports/sales` returns `orders`, `by_status`, `revenue`, and `best_seller`. Count all orders and their statuses. Sum totals only for delivered orders. Derive best seller from quantities of delivered line items grouped by `dish_name`.
- The web page supports registration, sign-in, ordering several dishes, and live order status. Staff can sign in, press **Start cooking**, and see the sales report. The customer can see a payment failure when the simulator produces one.

**Acceptance.** An order owner and staff can open the live stream. Another customer receives `404` before streaming begins. During processing the browser receives changes without manually refreshing, and the stream ends for each terminal status. In a mixed-status dataset, only delivered orders contribute to revenue and best-seller quantities. In two browser windows, register and sign in as a customer, place a multi-dish order, sign in as staff, start cooking, observe delivery in the customer window, and verify the sale in the staff window. Run `uv run pytest tests/phase-2-test/test_7_live.py -x`.

## Required bonuses

Source slide 71. Each bonus must have focused tests and integrate with the core flow. The Phase 2 starter tests remain the baseline.

| Bonus | Required behavior | Acceptance |
| --- | --- | --- |
| Staff menu administration | Staff create dishes through `POST /menu` and change them through `PATCH /menu/{dish_id}`. Use the persisted menu as the source for browsing and order prices. Keep existing order lines priced as recorded when placed. | Staff can add and edit a dish. The public menu and subsequent orders reflect the change. A customer cannot write to the menu, and a request without valid credentials is rejected. |
| Dish photos | Use FastAPI `UploadFile` to accept dish photos. Persist the photo and its association with the dish across app restarts and redeployments. Display an uploaded photo with the matching dish on the menu. Keep the supplied core menu response fields compatible with the tests. | Upload a photo for one dish, restart the app, and open the menu in a fresh browser session. The same photo appears with the correct dish. Verify the deployed app still serves it after redeployment. Test invalid uploads once the upload rules are defined. |
| Account lockout | Lock an account for one minute after five wrong passwords. Reset the failure count after a successful login. Preserve the generic login response and the unknown-user dummy hash path. | With a controllable clock, verify four wrong passwords do not lock the account, the fifth starts a one-minute lockout, valid credentials cannot obtain a token during the lockout, and valid credentials work after expiration and clear the failure count. |
| Customer–kitchen chat | Provide a WebSocket channel for the order owner and kitchen staff to exchange messages about that order. Persist messages by order. Show earlier messages in conversation order when an authorized participant opens or rejoins the chat, including messages sent while they were offline. Apply the same authorization to live messages and history. | The order owner and staff can each send and receive a message. After disconnecting and restarting the app, an authorized participant can reopen chat and see the earlier messages. An unrelated customer cannot join, read the history, or send to the conversation. SSE status tracking still works. |
| MCP menu | Expose a read-only menu tool through the app's MCP integration. Use the same data and public visibility rules as the menu API. | An MCP client can discover the menu tool and read current menu information. Menu updates made by staff are reflected in the tool's results. |

## Required deployment and architecture extensions

Source slide 71. Verify these extensions alongside the seven core milestones and five bonuses.

| Extension | Required behavior | Acceptance |
| --- | --- | --- |
| Vercel and PostgreSQL | Deploy Dhaba Express Online on Vercel with persistent PostgreSQL, such as Neon. Supply runtime secrets through deployment configuration. Use durable storage for dish photos and persisted chat. | Open the deployed frontend and complete the customer and staff flow from registration to delivery. Redeploy and verify that existing accounts, orders, dish photos, and chat history are still available. |
| Next.js and CORS | Provide a separate Next.js frontend that calls the FastAPI API from a configured origin. Configure CORS for the frontend's HTTP API calls, including authenticated requests and the SSE stream. The frontend supports the core customer and staff flows, dish photos, and chat. Preserve FastAPI's same-origin `/` and `/app.js` behavior covered by the starter tests. | Open Next.js and FastAPI on separate configured origins. Register, sign in, place an order, start cooking as staff, watch live status, open chat, and view sales. The browser blocks cross-origin API access from an unapproved origin. |
| Alembic | Provide versioned database migrations for the Phase 2 schema on PostgreSQL and the supported local SQLite setup. Include schema changes for the approved bonuses and extensions. | Apply migrations to an empty database and start the app. Apply an upgrade to a populated Phase 2 database and verify existing data remains available. |
| Refresh tokens | Let a signed-in user obtain a new access token with a valid refresh token when the access token expires. Keep the existing access-token login and protected API contracts. Validate refresh tokens and reject missing, invalid, or expired ones. | Expire an access token, refresh it without signing in again, and use the replacement on a protected route. A malformed or expired refresh token fails to renew access. Verify the browser session can continue after a successful refresh. |

The deployed chat must work across function instances. Reconnecting must restore authorized history and resume live messages. The deployed SSE client must reconnect when a connection ends before a terminal order status. Verify that the deployed kitchen can finish claimed batches within the runtime model and retains the existing two-stove and payment guarantees. Function duration also applies to streaming and background work. [Vercel WebSocket documentation](https://vercel.com/docs/functions/websockets), [Vercel function duration documentation](https://vercel.com/docs/errors/function_invocation_timeout)

## Verification and submission

Source slides 51–52 and 69–71.

- Run each milestone with `-x`, for example `uv run pytest tests/phase-2-test/test_1_setup.py -x`. Run the full core suite with `uv run pytest tests/phase-2-test` and run the verification for all bonuses and deployment extensions. Use FastAPI `TestClient` as a context manager for tests that exercise app startup. Keep the supplied core fixtures and helpers intact.
- Tests use an isolated database, fake weather, and simulated payment. Exercise payment failure and weather failure with test doubles. Tests require no internet or real money. Clear dependency overrides after use.
- Submit a GitHub repository link, the deployed app URL, a README explaining how to run the app locally, apply migrations, and configure the deployment, and a short video or screenshots showing one order from registration to delivery. Verify that `.env` is excluded from the submission.
- The 100 core marks cover passing 67 tests and the end-to-end flow (35), API design (15), security (20), background kitchen processing (15), and explaining any selected file without AI (15). The brief offers 10 extra marks for one bonus with a focused test.

## Implementation defaults for unspecified details

The following defaults apply to this implementation and are subject to review. Usernames match lowercase letters, digits and underscores, 3–20 characters. The secret key minimum is 32 bytes. Staff can use the authenticated self-order routes, which always scope the list to the caller. Orders default to a page size of 20 and offset zero, with descending ID breaking creation-time ties. An empty sales report has zero orders and revenue, an empty status map, and a null best seller. Best-seller ties use alphabetical dish name. The SSE client reconnects if the configured stream lifetime expires before a terminal state.

Seed prices in ID order are Rs 80, 40, 150, 250, 350, 450, 1200, and 900. Biryani, Seekh Kabab, Karahi, and the unavailable Nihari are spicy. Menu writes accept name, price, spice, and availability fields. Staff read all dishes, including sold-out entries, through `GET /menu/manage`. Dish photos use staff-only multipart `PUT /menu/{dish_id}/photo` and public `GET /menu/{dish_id}/photo` for available dishes. Accept JPEG, PNG, and WebP up to 2 MiB and 16 million pixels. Store the image and dish association in the Phase 2 database.

Order chat uses `/orders/{order_id}/chat` over WebSockets. The first JSON message authenticates the connection with an access token and an optional last-seen ID. Subsequent messages carry up to 1,000 characters of text. Saved messages carry an ID, author, text, and timestamp. The public MCP tool `list_menu` uses the menu's read filters.

Refresh credentials are opaque, stored as digests, and rotated on use. They expire after seven days by default. `POST /auth/refresh` renews the session and `POST /auth/logout` revokes the supplied refresh credential. The browser receives the credential in a scoped HTTP-only cookie and uses the existing Bearer access token contract for API requests.

The Vercel deployment uses PostgreSQL as the durable store for orders, history, and photos. The initial request starts kitchen work in the background. A scheduled recovery route resumes unfinished PostgreSQL orders. Database transaction locks coordinate per-order processing and stove slots across workers. The checked-in one-minute schedule requires Vercel Pro or Enterprise.
