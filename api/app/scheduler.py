import asyncio
import logging

from app.db import SessionLocal
from app.services.recurring import run_due

logger = logging.getLogger(__name__)


def _run_once() -> int:
    with SessionLocal() as db:
        return run_due(db)


async def run_scheduler(poll_seconds: int) -> None:
    """Background loop that posts due recurring expenses every ``poll_seconds``."""
    logger.info("Recurring expense scheduler started (every %ss)", poll_seconds)
    while True:
        try:
            created = await asyncio.to_thread(_run_once)
            if created:
                logger.info("Posted %d recurring expense(s)", created)
        except Exception:
            pass
        await asyncio.sleep(poll_seconds)
