from secrets import compare_digest

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request

from app import kitchen
from app.config import get_settings
from app.database import SQLITE
from app.schemas import CookStarted
from app.security import StaffUser
from app.services import WeatherClient

router = APIRouter(tags=["kitchen"])


@router.post("/kitchen/cook", status_code=202)
def start_cooking(staff: StaffUser, client: WeatherClient, background: BackgroundTasks) -> CookStarted:
    claimed = kitchen.claim_waiting_orders()
    if claimed:
        background.add_task(kitchen.process_all, claimed, client)
    return CookStarted(waiting=len(claimed))


@router.get("/internal/kitchen/resume", include_in_schema=False)
async def resume_kitchen(request: Request, client: WeatherClient) -> dict:
    secret = get_settings().cron_secret
    provided = request.headers.get("authorization", "")
    if SQLITE or secret is None or not compare_digest(provided.encode(), f"Bearer {secret.get_secret_value()}".encode()):
        raise HTTPException(404, "Not found")
    pending = kitchen.pending_orders()
    await kitchen.process_all(pending, client)
    return {"checked": len(pending)}
