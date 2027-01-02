from fastapi import APIRouter

from app.api.health import router as health_router
from app.contexts.identity.presentation.router import router as identity_router
from app.contexts.ledger.presentation.router import router as ledger_router
from app.contexts.schedule.presentation.router import router as schedule_router

api_router = APIRouter(prefix="/api")

api_router.include_router(health_router)

# Context routers. `uv run python -m tools.scaffold context <name>` adds the import above and a line below.
# fastddd:routers:start
api_router.include_router(identity_router)
api_router.include_router(ledger_router)
api_router.include_router(schedule_router)
# fastddd:routers:end
