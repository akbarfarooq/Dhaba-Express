# Dhaba Express Online — Phase 2 Implementation Plan

## Delivery scope

Implement the seven core milestones, five required bonuses, and five deployment extensions in the [Phase 2 specification](spec.md). Use the [supplied Phase 2 tests](../../tests/phase-2-test/) as the core regression suite. Develop in stages and release the agreed scope together. Phase 1 compatibility and data migration remain outside this release.

## Implementation approach

- Build the FastAPI backend at `app.main:app` with Python 3.12+, SQLModel, and the Phase 2 configuration and test contracts. Reuse suitable Phase 1 business logic. Reconcile project dependencies and `uv.lock` when implementing the backend.
- Use a fresh SQLite database locally and isolated SQLite databases in the supplied tests. Connect the deployed FastAPI backend directly to a fresh hosted PostgreSQL database through `DATABASE_URL`. Use Neon as the proposed host, subject to account and project availability. Keep connection credentials in deployment settings.
- Introduce Alembic once the core model is established. Include later model changes in versioned migrations. Keep test database initialization compatible with the supplied fixtures. Apply migrations explicitly in the deployment workflow, then initialize menu and staff seed data idempotently.
- Keep the same-origin FastAPI page and its core journey working. Build a separate Next.js interface against the same API for the deployed customer and staff experience. Configure allowed frontend origins for authenticated HTTP and SSE, and authorize WebSocket access separately.
- Keep durable order and chat state in the database. Select persistent photo storage and a way for chat messages to reach participants connected to different instances. Confirm the deployed kitchen execution model early so concurrent requests and runtime limits can be tested without changing the core API.

## Implementation stages

| Stage | Work | Exit check |
| --- | --- | --- |
| A. Baseline and decisions | Review the kit, Phase 1 code, and environment template. Confirm missing public contracts from the spec. Identify the PostgreSQL driver, hosting and storage dependencies, kitchen execution model, chat delivery mechanism, and refresh-token lifecycle. | Known baseline failures and decisions are recorded. Unresolved details are assigned to the stage they affect. |
| B. Foundation and contracts | Implement startup, settings, SQLModel tables and sessions, seed data, middleware, domain errors, health, public schemas, and the Alembic baseline. | Core milestones 1–2 pass. The app starts twice against the same database without duplicating seed data. An empty PostgreSQL database can be migrated and seeded. |
| C. Menu, accounts, and orders | Build public menu reads, Argon2 registration and token auth, staff authorization, multi-dish creation, order listing, shared ownership checks, and cancellation. | Core milestones 3–5 pass. Invalid orders leave no partial writes. A customer's private order returns the same `404` as a missing order for another customer. |
| D. Processing, live status, and reporting | Add atomic kitchen claiming, payment retries, weather fallback, two-stove execution, persisted statuses, SSE, staff sales, and the same-origin browser flow. | Core milestones 6–7 pass. All 67 supplied cases pass together. Run the customer-to-staff journey in two browser sessions. |
| E. Bonuses and session renewal | Add staff menu writes, durable dish photos, account lockout, persistent WebSocket chat, the read-only MCP menu tool, and refresh tokens. Add the required migrations and focused regression tests. | Each feature passes its spec acceptance criteria, including permission boundaries, persistence, and browser access. The core suite remains green. |
| F. Frontend and container delivery | Connect Next.js to the backend, implement customer and staff screens with SSE reconnect, chat and history, photos, and token renewal. Configure CORS and provide documented Docker build and run workflows. | The customer and staff journey works on separate origins and in the documented container setup. Unapproved origins fail cross-origin HTTP access. |
| G. Deployment and release verification | Provision the approved fresh PostgreSQL database and durable storage, configure Vercel, apply migrations, deploy, and verify the release against hosted infrastructure. | Hosted order processing and realtime flows work. Accounts, orders, photos, and chat survive a redeploy. The README, repository link, app URL, and order walkthrough are ready. |

## Data consistency and deployment checks

- Use a conditional transaction for cancellation and kitchen claim so both cannot win on the same order. Persist order items with their price snapshots in the order transaction.
- Keep overlapping kitchen batches within the two-stove limit and verify that deployment retries or overlapping invocations cannot charge an order twice. Test the hosted execution path against runtime limits and isolate simulated payment failures to their order.
- Verify chat history and live messages use the same order authorization and remain available across reconnects and instances. Verify SSE resumes from the current persisted status after a disconnect and closes on a terminal status.
- Test migrations on a fresh SQLite database and fresh PostgreSQL database, then test upgrades of populated Phase 2 databases. Verify seeded IDs and newly created records work together on PostgreSQL.
- Record photo upload limits, chat and menu APIs, refresh-token lifecycle, and remaining observable defaults in the specification before implementing those contracts. Use the existing specification to resolve behavior the supplied tests already establish.

## Verification and handoff

Run each milestone test file with `-x`, then run `uv run pytest tests/phase-2-test` for all 67 core cases. Add focused coverage for bonuses, renewal, and concurrency and persistence cases the core suite does not exercise. Use test doubles for payment and weather and disposable databases for verification.

Run the full order journey through the same-origin page, Next.js on a separate origin, the container setup, and the Vercel deployment. Include failure and authorization cases, migration and redeploy checks, and cross-instance chat. Keep the supplied tests and fixtures intact. Prepare setup, deployment, migration, and verification instructions and the demo required by the spec.

The [task checklist](task.md) breaks these stages into implementation work and verification checkpoints.
