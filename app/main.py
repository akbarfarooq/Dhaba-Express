from pathlib import Path
from time import perf_counter

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from app.config import get_settings
from app.database import engine, init_db
from app.errors import DhabaError
from app.routers import auth, chat, kitchen, menu, orders, reports
from app.schemas import DishPublic, MenuFilter
from app.security import ensure_staff_account

settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    dependencies=[Depends(init_db, scope="lifespan"), Depends(ensure_staff_account, scope="lifespan")],
)


class ProcessTimeMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        started = perf_counter()

        async def timed_send(message):
            if message["type"] == "http.response.start":
                message.setdefault("headers", []).append(
                    (b"x-process-time", str(perf_counter() - started).encode("ascii"))
                )
            await send(message)

        await self.app(scope, receive, timed_send)


app.add_middleware(
    CORSMiddleware, allow_origins=settings.origins, allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT"], allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(ProcessTimeMiddleware)


@app.exception_handler(DhabaError)
async def dhaba_error_handler(request: Request, error: DhabaError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.status_code)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


for router in (menu.router, auth.router, orders.router, chat.router, kitchen.router, reports.router):
    app.include_router(router)

mcp = app.mcp()


@mcp.tool
def list_menu(max_price: int | None = None, spicy: bool | None = None, search: str | None = None) -> list[DishPublic]:
    """List available dishes with optional price, spice, and name filters."""
    with Session(engine) as session:
        return menu.public_menu(session, MenuFilter(max_price=max_price, spicy=spicy, search=search))


app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True), name="web")
