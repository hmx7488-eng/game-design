"""
边框管理 API — 上传 + 自动窗口检测 + 列表
"""
import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException
from sqlmodel import Session

from ..config import settings
from ..database import engine
from ..models import Border
from ..services.border_service import detect_window, extract_border

router = APIRouter(prefix="/api/borders", tags=["borders"])


@router.get("")
def list_borders():
    with Session(engine) as session:
        borders = session.query(Border).all()
        return {
            "total": len(borders),
            "items": [
                {
                    "id": b.id,
                    "name": b.name,
                    "file_path": b.file_path,
                    "window": {"x": b.window_x, "y": b.window_y,
                               "w": b.window_w, "h": b.window_h},
                    "created_at": b.created_at.isoformat() if b.created_at else None,
                }
                for b in borders
            ],
        }


@router.post("")
async def upload_border(file: UploadFile = File(...)):
    """上传边框 PNG，自动检测游戏窗口坐标"""
    if not file.filename or not file.filename.lower().endswith(".png"):
        raise HTTPException(status_code=400, detail="只接受 PNG 格式的边框文件")

    os.makedirs(settings.borders_dir, exist_ok=True)
    file_path = os.path.join(settings.borders_dir, file.filename)

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # 自动检测窗口
    window = detect_window(file_path)
    if "error" in window:
        os.remove(file_path)
        raise HTTPException(status_code=400, detail=window["error"])

    with Session(engine) as session:
        border = Border(
            name=file.filename,
            file_path=file_path,
            window_x=window["x"],
            window_y=window["y"],
            window_w=window["width"],
            window_h=window["height"],
        )
        session.add(border)
        session.commit()
        session.refresh(border)
        return {
            "id": border.id,
            "name": border.name,
            "file_path": border.file_path,
            "window": window,
        }


@router.get("/{border_id}/preview")
def preview_border(border_id: int):
    from fastapi.responses import FileResponse
    with Session(engine) as session:
        b = session.query(Border).get(border_id)
        if not b or not os.path.isfile(b.file_path):
            raise HTTPException(status_code=404, detail="边框不存在")
        return FileResponse(b.file_path, media_type="image/png")


@router.delete("/{border_id}")
def delete_border(border_id: int):
    with Session(engine) as session:
        b = session.query(Border).get(border_id)
        if not b:
            raise HTTPException(status_code=404, detail="边框不存在")
        if os.path.isfile(b.file_path):
            os.remove(b.file_path)
        session.delete(b)
        session.commit()
        return {"id": border_id, "status": "deleted"}
