from app.contexts.ledger.domain.ports import UserTimeZones
from app.platform.auth.checker import UserAccessReader


class PlatformUserTimeZones(UserTimeZones):
    """Blocked users count too: their records must not have gaps if they are unblocked."""

    def __init__(self, users: UserAccessReader) -> None:
        self._users = users

    async def get(self, user_id: str) -> str | None:
        access = await self._users.get(user_id)
        return access.time_zone if access else None
