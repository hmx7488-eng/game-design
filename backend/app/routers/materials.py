"""
素材库 API — GET /api/materials, DELETE /api/materials/:id
"""
from fastapi import APIRouter, Query, HTTPException
from ..services.material_service import scan_materials, get_material_by_id, delete_material

router = APIRouter(prefix="/api/materials", tags=["materials"])


@router.get("")
def list_materials(
    type: str = Query(default="", description="素材类型筛选"),
    category: str = Query(default="", description="分类名称筛选"),
):
    """
    获取素材列表。支持按 type 和 category 筛选。

    素材类型: effect / sticker / text_animation / overlay / other
    """
    items = scan_materials(type_filter=type, category_filter=category)
    return {
        "total": len(items),
        "items": [
            {
                "id": it.id,
                "type": it.type,
                "category": it.category,
                "name": it.name,
                "png_path": it.png_path,
                "mp4_path": it.mp4_path,
            }
            for it in items
        ],
    }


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
        "png_path": item.png_path,
        "mp4_path": item.mp4_path,
    }


@router.delete("/{material_id}")
def remove_material(material_id: int):
    ok = delete_material(material_id)
    if not ok:
        raise HTTPException(status_code=404, detail="素材不存在或删除失败")
    return {"status": "deleted", "id": material_id}
