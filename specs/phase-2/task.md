# Dhaba Express Online — Phase 2 Task Checklist

Work through the [implementation plan](plan.md) in stage order. The [Phase 2 specification](spec.md) defines completion. Run the listed focused checks at each milestone. Tasks with unresolved contracts can wait while independent work proceeds.

## A. Baseline and decisions

- [x] A01 Review `pyproject.toml`, `uv.lock`, `.env.example`, Phase 1 modules, and the supplied Phase 2 tests. Identify reusable logic and record the initial result of `uv run pytest tests/phase-2-test`.
- [x] A02 Resolve and record open public behavior before its implementation, including seed details, validation and pagination defaults, report edge cases, and the menu write, photo, chat, and MCP contracts.
- [x] A03 Verify direct PostgreSQL connectivity with psycopg and document Neon provisioning and `DATABASE_URL` for Vercel. Keep SQLite for local runs and the test fixtures.
- [x] A04 Confirm durable photo storage, cross-instance chat delivery, the deployed kitchen execution model, configured frontend origins, and the refresh-token lifecycle. Record decisions in the spec or directly related implementation docs.

## B. Foundation and contracts

### Milestone 1 — Settings, database, and startup

- [x] B01 Set up the `app.main:app` package. Reconcile dependencies and lockfile, and provide typed cached settings and the local environment template.
- [x] B02 Define core SQLModel tables and relationships. Configure the SQLite and PostgreSQL engines, a yielding session dependency, and consistent transaction boundaries.
- [x] B03 Implement database startup, the eight test-backed menu seed records, and idempotent staff provisioning using the same password hashing as auth. Check startup against a clean database and a restart against the same database.
- [x] B04 Add health, timing middleware, the domain error handler, and logging that excludes credentials. Register API routes before mounting the same-origin static site.
- [x] B05 Set up the Alembic baseline for the core tables. Verify a clean migration and startup on SQLite and a disposable PostgreSQL database, including new dish IDs after the seed.
- [x] B06 Run `uv run pytest tests/phase-2-test/test_1_setup.py -x` and smoke-test `/health` and `/docs`.

### Milestone 2 — Pydantic schemas

- [x] B07 Implement username normalization, password validation, public user and dish responses, and menu filters. Check documented input boundaries.
- [x] B08 Implement order inputs, duplicate-dish checks, address and note rules, public order and item responses, computed quantity count, and status event validation.
- [x] B09 Run `uv run pytest tests/phase-2-test/test_2_schemas.py -x` and verify the schema checks run without database setup.

## C. Menu, accounts, and orders

### Milestone 3 — Menu

- [x] C01 Implement public menu listing and detail, availability filtering, name ordering, and price, spice, and case-insensitive search filters.
- [x] C02 Confirm invalid filters, empty results, sold-out dishes, detail IDs, and exact public response fields with `uv run pytest tests/phase-2-test/test_3_menu.py -x`.

### Milestone 4 — Accounts and authentication

- [x] C03 Implement customer registration with normalized uniqueness, Argon2 hashes, and public user output. Add the generic login failure and unknown-user dummy verification path.
- [x] C04 Implement OAuth2 form login, signed and expiring Bearer access tokens, `/auth/me`, and current-user and staff dependencies.
- [x] C05 Run `uv run pytest tests/phase-2-test/test_4_auth.py -x`. Verify invalid credentials and tokens, duplicate usernames, and staff provisioning.

### Milestone 5 — Orders and cancellation

- [x] C06 Load requested dishes in one query and reject unknown or unavailable items. Calculate line totals from database prices and save the order and line items in one transaction.
- [x] C07 Implement own-order listing, status filtering and pagination, and the ownership check for individual orders.
- [x] C08 Implement cancellation as a conditional update from `placed`. Return the specified order or error and reuse the per-order access check.
- [x] C09 Run `uv run pytest tests/phase-2-test/test_5_orders.py -x`. Verify rejected orders leave no partial data and unrelated customers cannot read or cancel an order.

## D. Kitchen, live status, and reporting

### Milestone 6 — Payment, weather, and kitchen

- [x] D01 Implement the simulated payment provider, the configurable per-attempt timeout, the three-attempt retry limit, and the per-order failure path.
- [x] D02 Implement the lifespan-scoped weather client, configured coordinates, rain estimate, and safe fallback with test doubles.
- [x] D03 Atomically claim waiting orders, return `202` with the claim count, and run processing in the background. Persist each state, enforce the two-stove limit across overlapping batches, and record the delivery estimate.
- [x] D04 Run `uv run pytest tests/phase-2-test/test_6_kitchen.py -x`. Add focused concurrency checks for overlapping claims, claim versus cancellation, and the stove limit across batches. Verify one failing payment does not stop other orders.

### Milestone 7 — Live status, sales, and browser flow

- [x] D05 Add authorized SSE with initial status, updates based on persisted state, terminal closure, and fresh database sessions for reads.
- [x] D06 Add the staff-only sales report with status counts, delivered revenue, and the best seller by delivered quantity.
- [x] D07 Provide the same-origin page and `/app.js` with customer registration, login, menu, ordering, and tracking, plus staff cooking and sales.
- [x] D08 Verify all 67 core cases, including simulated payment failure. Verify a successful order using separate browser sessions for staff and customer.

## E. Required bonuses and refresh tokens

- [x] E01 Add staff-only menu creation and editing. Test authorization, public menu visibility, price updates on future orders, and retained prices on existing order lines.
- [x] E02 Implement dish photo uploads, validation, durable storage, and display. Keep core menu response shapes compatible. Test persistence across a restart and rejection of invalid uploads.
- [x] E03 Add persisted account lockout after five wrong passwords, one-minute expiry, and failure count reset on successful login. Test with a controllable clock and verify generic errors.
- [x] E04 Add authorized per-order WebSocket chat and persist messages. Deliver saved history on reconnect, including offline messages. Test cross-order isolation, reload and restart recovery, and live delivery across instances.
- [x] E05 Add the read-only MCP menu tool backed by the public menu rules. Verify discovery, menu reads, and visibility of staff changes.
- [x] E06 Implement refresh-token issuance and renewal according to the agreed lifecycle. Test access-token expiry followed by successful renewal, failed renewal with invalid or expired tokens, and unchanged behavior of the core login contract.
- [x] E07 Create and verify the data migrations required by photos, lockout, chat, and session storage as applicable. Test clean setup and upgrade with existing Phase 2 records on SQLite and PostgreSQL.
- [x] E08 Run the focused bonus and refresh tests, then rerun all 67 core tests.

## F. Next.js

- [x] F01 Build the separate Next.js frontend for the customer and staff journeys. Connect ordering, tracking, cooking, reporting, menu writes, and photos to the FastAPI API.
- [x] F02 Integrate session renewal, SSE reconnect before terminal status, and order chat with history and reconnect. Exercise these flows in the browser.
- [x] F03 Configure HTTP CORS for the approved frontend origins, authenticated fetch requests, and SSE. Verify browser access from an approved origin and rejection from an unapproved origin. Check WebSocket authorization independently.
- [x] F04 Build and start Next.js in production mode locally and smoke-test the customer-to-staff order flow.

## G. Hosted deployment and release verification

- [ ] G01 Provision the approved Vercel and hosting resources. Configure a fresh hosted PostgreSQL database, `DATABASE_URL`, durable photo storage, and required runtime secrets. Apply Alembic migrations and verify seeds.
- [ ] G02 Deploy FastAPI and Next.js, wire the configured origins, and verify the deployed kitchen completes claimed batches within runtime limits while preserving the two-stove and duplicate-payment guarantees.
- [ ] G03 Walk through registration, ordering, live status, staff cooking, delivery, sales, menu edits and photos, saved chat, and refresh-token renewal on the deployed app. Check chat across instances and SSE reconnection.
- [ ] G04 Redeploy and confirm that accounts, orders, dish photos, and chat history are still available. Recheck the permissions for staff routes, photos, and order chat.
- [x] G05 Run the final 67-case core suite and focused Phase 2 checks. Record verification results and any blockers against the spec acceptance criteria.
- [ ] G06 Update the README with local, migration, and deployment instructions. Verify no credentials or `.env` are committed. Prepare the repository link, deployed app URL, and short video or screenshots of one order from registration to delivery.

## Verification record

- 75 Phase 2 tests passed, including the 67 supplied cases and eight extension and concurrency cases.
- Alembic upgraded SQLite and PostgreSQL from the core revision to the current schema while preserving existing rows. Both database schemas matched the models.
- The PostgreSQL-backed deployment smoke test exercised the Next.js auth proxy, refresh, public menu, photo upload, CORS, concurrent kitchen claims, SSE, saved WebSocket chat, sales, and the scheduled recovery route.
- Headless Edge verified the production Next.js build in two browser sessions. See the [customer](../../docs/phase-2-demo/customer.png) and [staff](../../docs/phase-2-demo/staff.png) screenshots.
- Hosted acceptance checks require a provisioned Neon database and Vercel project URLs.
