import asyncio
import random

from app.config import get_settings


async def charge(order_id: int, amount: int) -> str:
    """Simulate a payment. The receipt is stable for a given order."""
    settings = get_settings()
    if settings.payment_max_delay:
        await asyncio.sleep(random.uniform(0, settings.payment_max_delay))
    if random.random() < settings.payment_fail_rate:
        raise ConnectionError("Simulated payment provider unavailable")
    return f"PAY-{order_id}-{amount}"
