"""
素材库 API — GET /api/materials, DELETE /api/materials/:id, 文件服务
"""
import os
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import FileResponse

from ..config import settings
from ..services.material_service import scan_materials, get_material_by_id, delete_material

router = APIRouter(prefix="/api/materials", tags=["materials"])


def _to_url(abs_path: str) -> str:
    """将本地绝对路径转为 API 代理 URL（路径相对于 img 目录）"""
    if not abs_path:
        return ""
    img_root = settings.img_dir.replace("\\", "/")
    rel = abs_path.replace("\\", "/")
    if rel.startswith(img_root):
        rel = rel[len(img_root):].lstrip("/")
    return f"/api/materials/file/{rel}"


def _find_file(rel_path: str) -> str:
    """在多个素材目录中查找文件，返回第一个匹配的绝对路径"""
    for md in settings.materials_dirs:
        candidate = os.path.join(md, rel_path)
        if os.path.isfile(candidate):
            return candidate
    # 也检查 img 根目录
    candidate = os.path.join(settings.img_dir, rel_path)
    if os.path.isfile(candidate):
        return candidate
    return ""


@router.get("")
def list_materials(
    type: str = Query(default="", description="素材类型筛选"),
    category: str = Query(default="", description="分类名称筛选"),
):
    """获取素材列表。路径转为 API URL，浏览器可直接加载。"""
    items = scan_materials(type_filter=type, category_filter=category)
    return {
        "total": len(items),
        "items": [
            {
                "id": it.id,
                "type": it.type,
                "category": it.category,
                "name": it.name,
                "png_url": _to_url(it.png_path),
                "mp4_url": _to_url(it.mp4_path),
            }
            for it in items
        ],
    }


@router.get("/file/{file_path:path}")
def serve_material_file(file_path: str):
    """提供素材文件的静态访问（从所有素材目录中查找）"""
    abs_path = _find_file(file_path)
    if not abs_path:
        raise HTTPException(status_code=404, detail="文件不存在")

    # 根据扩展名设置 MIME 类型
    media_type = "application/octet-stream"
    if file_path.endswith(".png"):
        media_type = "image/png"
    elif file_path.endswith(".mp4"):
        media_type = "video/mp4"
    elif file_path.endswith(".jpg") or file_path.endswith(".jpeg"):
        media_type = "image/jpeg"

    return FileResponse(abs_path, media_type=media_type)


@router.get("/{material_id}")
def get_material(material_id: int):
    item = get_material_by_id(material_id)
    if not item:
        raise HTTPException(status_code=404, detail="素材不存在")
    return {
        "id": item.id,
        "type": item.type,
        "category": item.category,
        "name": item.name,
        "png_url": _to_url(item.png_path),
        "mp4_url": _to_url(item.mp4_path),
    }


@router.delete("/{material_id}")
def remove_material(material_id: int):
    ok = delete_material(material_id)
    if not ok:
        raise HTTPException(status_code=404, detail="素材不存在或删除失败")
    return {"status": "deleted", "id": material_id}
