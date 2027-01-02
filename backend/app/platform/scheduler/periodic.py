"""Runs one job now and then every ``interval`` seconds, for as long as the app is up."""

import asyncio
from collections.abc import Awaitable, Callable

from app.shared.logging.logger import get_logger

logger = get_logger(__name__)


async def run_periodically(name: str, job: Callable[[], Awaitable[object]], interval: float) -> None:
    """Never ends by itself; cancel the task to stop it. A failed run is logged and tried again next time."""
    while True:
        try:
            await job()
        except Exception as exc:
            # The type only: database errors can carry amounts and memos (NFR-04).
            logger.error("Periodic job %s failed: %s", name, type(exc).__name__)
        await asyncio.sleep(interval)
