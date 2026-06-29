"""
WebSocket 实时进度推送
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..task_manager import task_manager

router = APIRouter()


@router.websocket("/ws/task/{task_id}")
async def task_websocket(ws: WebSocket, task_id: str):
    await ws.accept()
    task_manager.register_ws(task_id, ws)
    try:
        # 保持连接，等待消息
        while True:
            data = await ws.receive_text()
            # 客户端可以发送心跳或其他指令
            if data == "ping":
                await ws.send_text('{"event":"pong"}')
    except WebSocketDisconnect:
        pass
    finally:
        task_manager.unregister_ws(task_id, ws)
