"""
模板 CRUD API
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlmodel import Session
import json

from ..database import engine
from ..models import Template

router = APIRouter(prefix="/api/templates", tags=["templates"])


class TemplateCreate(BaseModel):
    name: str
    description: str = ""
    json_content: dict
    game_window: dict | None = None


class TemplateUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    json_content: dict | None = None
    game_window: dict | None = None


@router.get("")
def list_templates():
    with Session(engine) as session:
        templates = session.query(Template).all()
        return {
            "total": len(templates),
            "items": [
                {
                    "id": t.id,
                    "name": t.name,
                    "description": t.description,
                    "game_window": {
                        "x": t.game_window_x, "y": t.game_window_y,
                        "w": t.game_window_w, "h": t.game_window_h,
                    } if t.game_window_x is not None else None,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                    "updated_at": t.updated_at.isoformat() if t.updated_at else None,
                }
                for t in templates
            ],
        }


@router.get("/{template_id}")
def get_template(template_id: int):
    with Session(engine) as session:
        t = session.query(Template).get(template_id)
        if not t:
            raise HTTPException(status_code=404, detail="模板不存在")
        return {
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "json_content": json.loads(t.json_content) if t.json_content else {},
            "game_window": {
                "x": t.game_window_x, "y": t.game_window_y,
                "width": t.game_window_w, "height": t.game_window_h,
            } if t.game_window_x is not None else None,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "updated_at": t.updated_at.isoformat() if t.updated_at else None,
        }


@router.post("")
def create_template(data: TemplateCreate):
    with Session(engine) as session:
        t = Template(
            name=data.name,
            description=data.description,
            json_content=json.dumps(data.json_content, ensure_ascii=False),
        )
        if data.game_window:
            t.game_window_x = data.game_window.get("x", 0)
            t.game_window_y = data.game_window.get("y", 0)
            t.game_window_w = data.game_window.get("width", 0)
            t.game_window_h = data.game_window.get("height", 0)
        session.add(t)
        session.commit()
        session.refresh(t)
        return {"id": t.id, "name": t.name, "status": "created"}


@router.put("/{template_id}")
def update_template(template_id: int, data: TemplateUpdate):
    with Session(engine) as session:
        t = session.query(Template).get(template_id)
        if not t:
            raise HTTPException(status_code=404, detail="模板不存在")
        if data.name is not None:
            t.name = data.name
        if data.description is not None:
            t.description = data.description
        if data.json_content is not None:
            t.json_content = json.dumps(data.json_content, ensure_ascii=False)
        if data.game_window is not None:
            t.game_window_x = data.game_window.get("x", 0)
            t.game_window_y = data.game_window.get("y", 0)
            t.game_window_w = data.game_window.get("width", 0)
            t.game_window_h = data.game_window.get("height", 0)
        session.commit()
        return {"id": template_id, "status": "updated"}


@router.delete("/{template_id}")
def delete_template(template_id: int):
    with Session(engine) as session:
        t = session.query(Template).get(template_id)
        if not t:
            raise HTTPException(status_code=404, detail="模板不存在")
        session.delete(t)
        session.commit()
        return {"id": template_id, "status": "deleted"}
