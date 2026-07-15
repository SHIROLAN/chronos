from fastapi import APIRouter

from app.api.routes.cache import router as cache_router
from app.api.routes.circuit_breakers import router as cb_router
from app.api.routes.compare import router as compare_router
from app.api.routes.events import router as events_router
from app.api.routes.health import router as health_router
from app.api.routes.outbox import router as outbox_router
from app.api.routes.products import router as products_router
from app.api.routes.replay import router as replay_router
from app.api.routes.rollback import router as rollback_router
from app.api.routes.snapshots import router as snapshots_router
from app.api.routes.system import router as system_router
from app.websocket.routes import router as ws_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(products_router)
api_router.include_router(events_router)
api_router.include_router(replay_router)
api_router.include_router(snapshots_router)
api_router.include_router(cache_router)
api_router.include_router(compare_router)
api_router.include_router(rollback_router)
api_router.include_router(system_router)
api_router.include_router(outbox_router)
api_router.include_router(cb_router)

api_v2_router = APIRouter(prefix="/api/v2")
api_v2_router.include_router(health_router)
api_v2_router.include_router(products_router)
api_v2_router.include_router(events_router)
api_v2_router.include_router(replay_router)
api_v2_router.include_router(snapshots_router)
api_v2_router.include_router(outbox_router)
api_v2_router.include_router(cb_router)

ws_router_final = ws_router
