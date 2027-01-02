"""Records subscriptions whose due date has come (FR-SUB-03 to 05). Safe to run on several servers at once."""

from datetime import date, datetime, timedelta

from app.contexts.ledger.domain.calendar import local_today
from app.contexts.ledger.domain.ports import Clock, UserTimeZones
from app.contexts.ledger.domain.repository import SubscriptionRepository
from app.contexts.ledger.domain.subscription import Subscription
from app.shared.logging.logger import get_logger

logger = get_logger(__name__)

# No time zone is further ahead of UTC than this, so nobody's today is later.
MAX_UTC_OFFSET = timedelta(hours=14)


async def record_due(
    subscriptions: SubscriptionRepository, subscription: Subscription, today: date, now: datetime
) -> bool:
    """Records every missed occurrence, oldest first. False when someone else changed the subscription meanwhile."""
    while subscription.is_due(today):
        if not await subscriptions.record(subscription, subscription.record_next(now)):
            return False
    return True


class SubscriptionRecorder:
    def __init__(self, subscriptions: SubscriptionRepository, time_zones: UserTimeZones, clock: Clock) -> None:
        self._subscriptions = subscriptions
        self._time_zones = time_zones
        self._clock = clock

    async def run(self) -> None:
        now = self._clock.now()
        for subscription in await self._subscriptions.list_due((now + MAX_UTC_OFFSET).date()):
            try:
                time_zone = await self._time_zones.get(subscription.user_id)
                if time_zone is not None:
                    await record_due(self._subscriptions, subscription, local_today(now, time_zone), now)
            except Exception as exc:
                # One bad row must not stop the others. The type only, no amounts or names (NFR-04).
                logger.error("Recording a subscription failed: %s", type(exc).__name__)
