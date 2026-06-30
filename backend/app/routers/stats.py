"""
仪表盘统计 API
"""
from fastapi import APIRouter
from sqlmodel import Session, func

from ..database import engine
from ..models import Task, Template, Border, Material
from ..services.material_service import scan_materials

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
def get_stats():
    """返回仪表盘需要的所有统计数据"""
    with Session(engine) as session:
        total_tasks = session.query(func.count(Task.id)).scalar() or 0
        completed_tasks = session.query(func.count(Task.id)).filter(Task.status == "completed").scalar() or 0
        failed_tasks = session.query(func.count(Task.id)).filter(Task.status == "failed").scalar() or 0
        running_tasks = session.query(func.count(Task.id)).filter(Task.status == "running").scalar() or 0

        total_templates = session.query(func.count(Template.id)).scalar() or 0
        total_borders = session.query(func.count(Border.id)).scalar() or 0

        recent_tasks = (
            session.query(Task)
            .order_by(Task.created_at.desc())
            .limit(5)
            .all()
        )

    materials = scan_materials()
    material_by_type: dict[str, int] = {}
    for m in materials:
        material_by_type[m.type] = material_by_type.get(m.type, 0) + 1

    return {
        "tasks": {
            "total": total_tasks,
            "completed": completed_tasks,
            "failed": failed_tasks,
            "running": running_tasks,
        },
        "materials": {
            "total": len(materials),
            "by_type": material_by_type,
        },
        "templates": total_templates,
        "borders": total_borders,
        "recent_tasks": [
            {
                "task_id": t.task_id,
                "status": t.status,
                "phase": t.phase,
                "progress_message": t.progress_message,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in recent_tasks
        ],
    }
