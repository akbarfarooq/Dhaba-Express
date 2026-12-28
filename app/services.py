import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Annotated

import httpx2
from fastapi import Depends

from app import payment_company
from app.config import get_settings
from app.errors import PaymentFailed

logger = logging.getLogger(__name__)


async def shared_weather_client() -> AsyncIterator[httpx2.AsyncClient]:
    async with httpx2.AsyncClient(timeout=5) as client:
        yield client


async def weather_client(
    client: Annotated[httpx2.AsyncClient, Depends(shared_weather_client, scope="lifespan")],
) -> httpx2.AsyncClient:
    return client


WeatherClient = Annotated[httpx2.AsyncClient, Depends(weather_client)]


async def delivery_minutes(client: httpx2.AsyncClient) -> int:
    settings = get_settings()
    try:
        response = await client.get(settings.weather_url, params={
            "latitude": settings.city_lat, "longitude": settings.city_lon, "current": "rain",
        })
        response.raise_for_status()
        rain = float(response.json()["current"]["rain"])
    except (httpx2.HTTPError, ValueError, TypeError, KeyError) as error:
        logger.warning("Weather lookup failed (%s); using 30 minutes", type(error).__name__)
        return 30
    return 50 if rain > 0 else 30


async def take_payment(order_id: int, amount: int) -> str:
    for attempt in range(1, 4):
        try:
            async with asyncio.timeout(get_settings().payment_timeout):
                return await payment_company.charge(order_id, amount)
        except (TimeoutError, ConnectionError) as error:
            logger.warning("Payment attempt %s failed for order %s", attempt, order_id)
            if attempt == 3:
                raise PaymentFailed("Payment failed") from error
