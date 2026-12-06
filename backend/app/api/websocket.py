import asyncio
import json
import logging
from datetime import datetime
from typing import Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])

websocket_clients: Set[WebSocket] = set()

async def broadcast_data(data: dict):
    if not websocket_clients:
        return
    message = json.dumps(data, ensure_ascii=False)
    disconnected = set()
    for client in websocket_clients:
        try:
            await client.send_text(message)
        except Exception:
            disconnected.add(client)
    websocket_clients.difference_update(disconnected)

async def broadcast_typed(msg_type: str, data: dict):
    await broadcast_data({"type": msg_type, "data": data, "timestamp": datetime.now().isoformat()})

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # Accept api_key from header (preferred) or query param (backward compat)
    api_key = websocket.headers.get("x-api-key", websocket.query_params.get("api_key"))
    from backend.app.core.auth import (
        DEFAULT_API_KEY,
        FT1_API_KEY,
        _get_shared_password,
        _is_loopback,
        _is_valid_session_token,
    )
    shared_password = _get_shared_password()
    valid = False
    if api_key:
        if _is_valid_session_token(api_key, shared_password):
            valid = True
        elif api_key == FT1_API_KEY:
            valid = True
        elif api_key == DEFAULT_API_KEY and _is_loopback(websocket):
            valid = True
    if not valid:
        await websocket.close(code=4001, reason="Invalid API key")
        return
    await websocket.accept()
    websocket_clients.add(websocket)
    try:
        await websocket.send_json({
            'type': 'connected',
            'message': '已连接到实时数据推送',
            'timestamp': datetime.now().isoformat(),
        })

        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                if data == 'ping':
                    await websocket.send_json({'type': 'pong'})
            except asyncio.TimeoutError:
                try:
                    await websocket.send_json({'type': 'heartbeat'})
                except Exception:
                    break
    except (WebSocketDisconnect, ConnectionResetError):
        # ConnectionResetError: client disconnected abruptly (common on Windows)
        pass
    except Exception as e:
        logger.debug(f"WebSocket error: {e}")
    finally:
        websocket_clients.discard(websocket)
