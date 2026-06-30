"""
素材库管理服务 — 扫描所有 materials_output 目录（v1/v2/v3），每个变体独立展示
"""
import os
import re
from dataclasses import dataclass

from ..config import settings


@dataclass
class MaterialItem:
    id: int = 0
    type: str = ""
    category: str = ""
    name: str = ""
    png_path: str = ""
    mp4_path: str = ""


def _find_mp4_for_png(png_path: str, cat_dir: str) -> str:
    """给定 PNG 文件，在 animated/ 子目录下查找匹配的 MP4"""
    png_name = os.path.splitext(os.path.basename(png_path))[0]
    animated_dir = os.path.join(cat_dir, "animated")
    if not os.path.isdir(animated_dir):
        return ""

    # 匹配模式: png_name + _XX.mp4 (如 龙形倍数特效_01 → 龙形倍数特效_01_01.mp4)
    for f in sorted(os.listdir(animated_dir)):
        if f.startswith(png_name) and f.endswith(".mp4"):
            return os.path.join(animated_dir, f)
    return ""


def _scan_single_dir(materials_dir: str, type_filter: str, category_filter: str,
                      seen: set) -> list[MaterialItem]:
    """扫描单个素材目录, 每个 PNG 变体为一个独立项。跳过已见过的 png 文件名。"""
    items = []
    if not os.path.isdir(materials_dir):
        return items

    material_types = ["effects", "stickers", "text_animations", "overlays", "others"]
    if type_filter:
        material_types = [t for t in material_types if t == type_filter]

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

            # 收集该分类下的所有 PNG（根目录，不深入 animated 子目录）
            png_files = []
            for f in sorted(os.listdir(cat_dir)):
                fp = os.path.join(cat_dir, f)
                if os.path.isfile(fp) and f.endswith(".png"):
                    png_files.append(fp)

            for png_path in png_files:
                png_name = os.path.splitext(os.path.basename(png_path))[0]

                # 去重：同一个 png 文件名只取第一次出现的（优先 v1 > v2 > v3）
                key = f"{mtype}:{cat_name}:{png_name}"
                if key in seen:
                    continue
                seen.add(key)

                # 查找匹配的动画 MP4
                mp4_path = _find_mp4_for_png(png_path, cat_dir)

                # 快捷名称：分类名 + 变体编号
                name = cat_name
                match = re.search(r'_(\d+)$', png_name)
                if match:
                    name = f"{cat_name} #{match.group(1)}"

                items.append(MaterialItem(
                    id=0,
                    type=mtype[:-1] if mtype.endswith("s") else mtype,
                    category=cat_name,
                    name=name,
                    png_path=png_path,
                    mp4_path=mp4_path,
                ))

    return items


def scan_materials(type_filter: str = "", category_filter: str = "") -> list[MaterialItem]:
    """扫描所有素材目录，去重后返回统一列表"""
    all_items = []
    seen: set[str] = set()

    for md in settings.materials_dirs:
        items = _scan_single_dir(md, type_filter, category_filter, seen)
        all_items.extend(items)

    for i, item in enumerate(all_items):
        item.id = i + 1

    return all_items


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
