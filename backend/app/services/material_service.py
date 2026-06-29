"""
素材库管理服务 — 扫描 materials_output_v3 目录
"""
import os
from dataclasses import dataclass, field

from ..config import settings


@dataclass
class MaterialItem:
    id: int = 0
    type: str = ""
    category: str = ""
    name: str = ""
    png_path: str = ""
    mp4_path: str = ""


def scan_materials(type_filter: str = "", category_filter: str = "") -> list[MaterialItem]:
    """
    扫描 D:/project/demo/img/materials_output_v3/ 目录结构，
    返回素材列表。

    目录结构: materials_output_v3/
      effects/
        龙形倍数特效/
          0001.png
          0001.mp4 (如果是 animated/)
      stickers/
        wild金元宝贴纸/
          ...
    """
    items = []
    materials_dir = settings.materials_dir

    if not os.path.isdir(materials_dir):
        return items

    material_types = ["effects", "stickers", "text_animations", "overlays", "others"]
    if type_filter:
        material_types = [t for t in material_types if t == type_filter]

    item_id = 0
    for mtype in material_types:
        type_dir = os.path.join(materials_dir, mtype)
        if not os.path.isdir(type_dir):
            continue

        for cat_name in sorted(os.listdir(type_dir)):
            if category_filter and category_filter.lower() not in cat_name.lower():
                continue

            cat_dir = os.path.join(type_dir, cat_name)
            if not os.path.isdir(cat_dir):
                continue

            png_path = ""
            mp4_path = ""

            # 扫描 PNG（直接在该目录下 or animated/ 子目录下）
            for root, dirs, files in os.walk(cat_dir):
                for f in files:
                    fp = os.path.join(root, f)
                    if f.endswith(".png") and not png_path:
                        png_path = fp
                    if f.endswith(".mp4") and not mp4_path:
                        mp4_path = fp

            item_id += 1
            items.append(MaterialItem(
                id=item_id,
                type=mtype[:-1] if mtype.endswith("s") else mtype,
                category=cat_name,
                name=cat_name,
                png_path=png_path,
                mp4_path=mp4_path,
            ))

    return items


def get_material_by_id(material_id: int) -> MaterialItem | None:
    items = scan_materials()
    for item in items:
        if item.id == material_id:
            return item
    return None


def delete_material(material_id: int) -> bool:
    """删除素材文件（PNG + MP4）"""
    item = get_material_by_id(material_id)
    if not item:
        return False
    deleted = False
    for path in [item.png_path, item.mp4_path]:
        if path and os.path.isfile(path):
            os.remove(path)
            deleted = True
    return deleted
