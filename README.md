# Dhaba Express Online

Dhaba Express is a FastAPI restaurant ordering app with a Next.js frontend. Customers place multi-dish orders, follow delivery status live, and chat with staff about an order. Staff manage the menu and photos, start the two-stove kitchen, and review sales. Payments are simulated. The menu is also available as a read-only MCP tool.

## Run locally

Use Python 3.13, uv, and Node.js 22 or later. Copy `.env.example` to `.env` and replace `SECRET_KEY` and `STAFF_PASSWORD` with your own values.

```powershell
Copy-Item .env.example .env
uv sync --locked
uv run python -c "import secrets; print(secrets.token_hex(32))"
uv run alembic upgrade head
uv run fastapi dev
```

Open `http://localhost:8000` for the same-origin web page, `http://localhost:8000/docs` for the API, or connect an MCP client to `http://localhost:8000/mcp` using Streamable HTTP. The API seeds the menu and the configured staff account at startup. The local SQLite database defaults to `db/dhaba.db`. Configure `PAYMENT_FAIL_RATE=0` and `PAYMENT_MAX_DELAY=0` for a predictable demo.

To run the Next.js UI on a separate origin, use a second terminal.

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open `http://localhost:3000`. The frontend defaults to `http://localhost:8000` for API requests. Auth requests use a same-origin Next.js rewrite to keep the refresh cookie on the frontend's domain. Set `NEXT_PUBLIC_API_URL` before building when the API uses a different origin.

Sign in as staff in a separate browser session. Register a customer, place a multi-dish order, and click **Start cooking** in the staff session. Watch the customer status advance and refresh sales after delivery. Staff can open chat by order ID.

## Verify

```powershell
uv run pytest
uv run pytest tests/phase-2-test/test_6_kitchen.py -x
npm --prefix frontend run build
```

The default suite runs Phase 2. The supplied 67 cases use isolated SQLite and test doubles for weather and payments. Additional tests cover the bonuses and refresh sessions. Phase 1 instructions and its compatibility scope live on the completed Phase 1 branch.

## Deploy on Vercel

Create two Vercel projects from the repository. Configure the backend and deploy it first, then configure the frontend with its API URL. The checked-in backend configuration enables a one-minute recovery schedule, which requires Vercel Pro or Enterprise. That schedule resumes PostgreSQL orders left in progress when an invocation ends or a claimed batch exceeds its processing window. [Vercel schedule limits](https://vercel.com/docs/schedules/cron-jobs)

**Backend project.** Use the repository root and the FastAPI preset. Provision a fresh hosted PostgreSQL database, such as Neon. Add these environment variables to the Vercel backend project.

| Setting | Value |
| --- | --- |
| `DATABASE_URL` | Hosted PostgreSQL URL with SSL enabled |
| `SECRET_KEY` | A generated signing secret with at least 32 bytes |
| `STAFF_USERNAME`, `STAFF_PASSWORD` | Initial staff credentials |
| `FRONTEND_ORIGINS` | Exact Next.js origin or comma-separated approved origins |
| `SECURE_COOKIES` | `true` |
| `CRON_SECRET` | An independently generated secret for the scheduled kitchen worker |
| `FASTAPI_PUBLIC_URL` | Public backend URL for the MCP endpoint |

Set `DATABASE_URL` and the app settings in your deployment terminal, then run `uv run alembic upgrade head` from the repository root before the first deployment and before deploying later schema changes. Use a direct connection URL for migrations when the provider offers both direct and pooled connections. Production startup expects the migrated schema. Use separate database credentials for each environment that can change data. Keep credentials out of the repository. [FastAPI deployment guide](https://vercel.com/docs/frameworks/backend/fastapi)

**Frontend project.** Set the project root to `frontend`, choose Next.js and Node.js 22+, and enable **Include source files outside of the Root Directory in the Build Step**. The build copies the shared browser assets from `app/static`. Set `NEXT_PUBLIC_API_URL` to the public HTTPS backend URL and rebuild if that URL changes. If the frontend's final URL changes, update the backend's allowed origins and redeploy it. [Vercel monorepo setup](https://vercel.com/docs/monorepos/monorepo-faq)

**Hosted smoke test.** Check the backend's `/health`, then run the customer and staff journey from the frontend. Verify live status, photo uploads, saved chat and reconnect, menu edits, sales, and token renewal. Check the scheduled kitchen worker in Vercel's logs. Redeploy and verify that users, orders, photos, and chat still exist. Record the deployed URLs and the order walkthrough for submission.

## Project documents

- [Phase 2 specification](specs/phase-2/spec.md)
- [Implementation plan](specs/phase-2/plan.md)
- [Task checklist](specs/phase-2/task.md)
- Local demo screenshots of the [customer order](docs/phase-2-demo/customer.png) and [staff dashboard](docs/phase-2-demo/staff.png)
