import logging
from uuid import uuid4

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.websocket.manager import connection_manager

logger = logging.getLogger("chronos.ws_routes")

router = APIRouter()


@router.websocket("/ws/events")
async def websocket_events(
    websocket: WebSocket,
    room: str = Query(default="default"),
) -> None:
    client_id = str(uuid4())[:8]
    try:
        await connection_manager.connect(
            websocket, client_id, room=room
        )
        await connection_manager.send_history(websocket)
        while True:
            data = await websocket.receive_text()
            logger.debug(
                "WS_MESSAGE_RECEIVED",
                extra={
                    "client_id": client_id,
                    "data": data[:100],
                },
            )
    except WebSocketDisconnect:
        connection_manager.disconnect(client_id)
    except Exception:
        logger.exception(
            "WS_ERROR",
            extra={"client_id": client_id},
        )
        connection_manager.disconnect(client_id)
