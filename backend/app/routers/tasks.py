"""
任务查询 API
"""
from fastapi import APIRouter
from sqlmodel import Session

from ..database import engine
from ..models import Task

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("")
def list_tasks(limit: int = 50):
    with Session(engine) as session:
        tasks = session.query(Task).order_by(Task.created_at.desc()).limit(limit).all()
        return {
            "total": len(tasks),
            "items": [
                {
                    "task_id": t.task_id,
                    "status": t.status,
                    "phase": t.phase,
                    "progress": t.progress,
                    "progress_message": t.progress_message,
                    "output_path": t.output_path,
                    "error_message": t.error_message,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in tasks
            ],
        }


@router.get("/{task_id}")
def get_task(task_id: str):
    with Session(engine) as session:
        t = session.query(Task).filter(Task.task_id == task_id).first()
        if not t:
            return {"status": "not_found"}
        return {
            "task_id": t.task_id,
            "status": t.status,
            "phase": t.phase,
            "progress": t.progress,
            "progress_message": t.progress_message,
            "output_path": t.output_path,
            "error_message": t.error_message,
            "config_json": t.config_json,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "updated_at": t.updated_at.isoformat() if t.updated_at else None,
        }
