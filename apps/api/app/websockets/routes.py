from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.websockets.manager import manager
import structlog

logger = structlog.get_logger()
router = APIRouter()


@router.websocket("/ws/{topic}")
async def websocket_endpoint(websocket: WebSocket, topic: str):
    """
    WebSocket endpoint with topic subscriptions.
    Topics: global, signals, agents, market:{SYMBOL}, news, portfolio
    """
    await manager.connect(websocket, topic)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo heartbeat pings
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await manager.disconnect(websocket, topic)
        logger.info("ws_disconnected", topic=topic)
    except Exception as e:
        await manager.disconnect(websocket, topic)
        logger.error("ws_error", topic=topic, error=str(e))


@router.websocket("/ws")
async def websocket_global(websocket: WebSocket):
    await websocket_endpoint(websocket, "global")
