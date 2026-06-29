"""
边框服务 — 封装 libtv_cli.border
"""
import os
import sys

import cv2
import numpy as np

# 将 libtv-cli 添加到 Python path
LIBTV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "libtv-cli")
if LIBTV_PATH not in sys.path:
    sys.path.insert(0, LIBTV_PATH)

from libtv_cli.border import detect_window_region, extract_border_template, save_border_template
from libtv_cli.compose import _detect_window_from_alpha

from ..config import settings


def detect_window(border_path: str) -> dict:
    """
    检测边框 PNG 的游戏窗口位置。
    优先使用 alpha 通道检测，若未检测到则返回全帧窗口。
    """
    if not os.path.isfile(border_path):
        return {"x": 0, "y": 0, "width": 0, "height": 0, "error": f"文件不存在: {border_path}"}

    rgba = cv2.imread(border_path, cv2.IMREAD_UNCHANGED)
    if rgba is None:
        return {"x": 0, "y": 0, "width": 0, "height": 0, "error": "无法读取图片"}

    if rgba.shape[2] >= 4:
        # RGBA PNG — 使用 alpha 通道检测
        x, y, w, h = _detect_window_from_alpha(rgba)
    else:
        # 无 alpha 通道，默认整个帧
        h, w = rgba.shape[:2]
        x, y = 0, 0

    return {"x": int(x), "y": int(y), "width": int(w), "height": int(h)}


def extract_border(ref_video_path: str, frame_idx: int = None) -> str:
    """
    从参考视频提取边框模板，保存到 borders 目录。
    返回保存的文件路径。
    """
    os.makedirs(settings.borders_dir, exist_ok=True)
    window_rect = detect_window_region(ref_video_path)
    rgba = extract_border_template(ref_video_path, frame_idx=frame_idx, window_rect=window_rect)

    import datetime
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(settings.borders_dir, f"border_extracted_{ts}.png")
    save_border_template(rgba, out_path)
    return out_path
