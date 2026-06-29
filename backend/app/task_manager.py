"""
异步任务管理器 + WebSocket 广播
"""
import asyncio
import json
import uuid
from datetime import datetime
from typing import Optional

from .database import engine
from .models import Task
from sqlmodel import Session


class TaskManager:
    """管理正在运行的异步任务"""

    def __init__(self):
        self._running: dict[str, dict] = {}
        self._ws_clients: dict[str, list] = {}

    def create_task(self, config: dict) -> str:
        task_id = f"tsk_{uuid.uuid4().hex[:12]}"
        task = Task(
            task_id=task_id,
            status="pending",
            phase="init",
            progress=0.0,
            config_json=json.dumps(config, ensure_ascii=False),
        )
        with Session(engine) as session:
            session.add(task)
            session.commit()
        return task_id

    def update_task(self, task_id: str, **kwargs):
        with Session(engine) as session:
            task = session.query(Task).filter(Task.task_id == task_id).first()
            if task:
                for key, value in kwargs.items():
                    setattr(task, key, value)
                task.updated_at = datetime.utcnow()
                session.commit()

    def get_task(self, task_id: str) -> Optional[dict]:
        with Session(engine) as session:
            task = session.query(Task).filter(Task.task_id == task_id).first()
            if task:
                return {
                    "task_id": task.task_id,
                    "status": task.status,
                    "phase": task.phase,
                    "progress": task.progress,
                    "progress_message": task.progress_message,
                    "output_path": task.output_path,
                    "error_message": task.error_message,
                    "config_json": task.config_json,
                    "created_at": task.created_at.isoformat() if task.created_at else None,
                }
        return None

    async def broadcast(self, task_id: str, event: dict):
        """向所有注册的 WebSocket 客户端广播事件"""
        clients = self._ws_clients.get(task_id, [])
        dead = []
        message = json.dumps(event, ensure_ascii=False)
        for ws in clients:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            clients.remove(ws)

    def register_ws(self, task_id: str, ws):
        self._ws_clients.setdefault(task_id, []).append(ws)

    def unregister_ws(self, task_id: str, ws):
        clients = self._ws_clients.get(task_id, [])
        if ws in clients:
            clients.remove(ws)


task_manager = TaskManager()
