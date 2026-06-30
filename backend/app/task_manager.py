"""
异步任务管理器 + WebSocket 广播 + 任务取消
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
    """管理正在运行的异步任务，支持取消"""

    def __init__(self):
        self._running: dict[str, asyncio.Task] = {}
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

    def track_task(self, task_id: str, coro_task: asyncio.Task):
        """注册 asyncio Task，以便后续取消"""
        self._running[task_id] = coro_task

    def cancel_task(self, task_id: str) -> bool:
        """取消正在运行的任务。如果协程存在则取消它，但始终标记数据库状态为 cancelled。"""
        # 先检查任务是否存在且状态为 running
        current = self.get_task(task_id)
        if not current:
            return False
        if current.get("status") not in ("running", "pending"):
            return False

        # 尝试取消协程（如果还在内存中）
        coro_task = self._running.get(task_id)
        if coro_task and not coro_task.done():
            coro_task.cancel()

        # 无论如何都更新数据库状态
        self.update_task(task_id, status="cancelled",
                         progress_message="任务已取消")
        self.cleanup_task(task_id)
        return True

    def is_cancelled(self, task_id: str) -> bool:
        """检查任务是否已被取消"""
        coro_task = self._running.get(task_id)
        return coro_task.cancelled() if coro_task else False

    def cleanup_task(self, task_id: str):
        """清理已完成/已取消的任务引用"""
        self._running.pop(task_id, None)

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
