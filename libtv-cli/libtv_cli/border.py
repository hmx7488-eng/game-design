"""
边框模板提取模块 v1
- 从参考广告视频中自动检测游戏画面窗口位置
- 提取边框为 RGBA PNG（窗口区域透明，边框区域保留原图）
"""

import cv2
import numpy as np


def detect_window_region(ref_video_path: str, sample_frames: int = 5) -> tuple:
    """
    从参考广告视频中自动检测游戏画面窗口。

    策略：分析红色通道 R/(G+B) 比值。
    比值高 → 红色边框区域；比值低 → 游戏画面区域。
    水平和垂直方向分别扫描过渡边界。

    返回 (x, y, w, h) — 游戏画面在参考帧中的矩形区域。
    """
    cap = cv2.VideoCapture(ref_video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        cap.release()
        raise ValueError(f"无法读取视频: {ref_video_path}")

    # 均匀采样多帧，取平均边界
    frame_indices = np.linspace(0, total_frames - 1, min(sample_frames, total_frames),
                                dtype=int)

    top_edges, bottom_edges, left_edges, right_edges = [], [], [], []

    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret:
            continue

        h, w = frame.shape[:2]
        r = frame[..., 2].astype(np.float64)
        g = frame[..., 1].astype(np.float64)
        b = frame[..., 0].astype(np.float64)

        # 每行/每列的 R/(G+B) 比值
        row_ratio = r.mean(axis=1) / (g.mean(axis=1) + b.mean(axis=1) + 1.0)
        col_ratio = r.mean(axis=0) / (g.mean(axis=0) + b.mean(axis=0) + 1.0)

        # 边框阈值：ratio > 1.5 视为红色边框
        border_threshold = 1.5
        game_threshold = 1.0

        # 从上往下找：ratio 从 >1.5 降到 <1.0 → 进入游戏区域
        top_edge = 0
        for y in range(0, h):
            if row_ratio[y] < game_threshold:
                top_edge = y
                break
        # refine: 往上回溯找最后一个 ratio > border_threshold 的位置
        # 实际上第一个 ratio < game_threshold 就很准了

        # 从下往上找
        bottom_edge = h
        for y in range(h - 1, -1, -1):
            if row_ratio[y] < game_threshold:
                bottom_edge = y + 1
                break

        # 从左往右找
        left_edge = 0
        for x in range(0, w):
            if col_ratio[x] < game_threshold:
                left_edge = x
                break

        # 从右往左找
        right_edge = w
        for x in range(w - 1, -1, -1):
            if col_ratio[x] < game_threshold:
                right_edge = x + 1
                break

        top_edges.append(top_edge)
        bottom_edges.append(bottom_edge)
        left_edges.append(left_edge)
        right_edges.append(right_edge)

    cap.release()

    if not top_edges:
        raise ValueError("未能从任何帧检测到窗口边界")

    # 取中位数作为最终边界（鲁棒性更好）
    y = int(np.median(top_edges))
    h_end = int(np.median(bottom_edges))
    x = int(np.median(left_edges))
    w_end = int(np.median(right_edges))

    window_rect = (x, y, w_end - x, h_end - y)
    return window_rect


def extract_border_template(ref_video_path: str,
                             frame_idx: int = None,
                             window_rect: tuple = None) -> np.ndarray:
    """
    从参考片中提取一帧作为边框模板，游戏画面窗口区域设为透明。

    参数:
        ref_video_path: 参考广告视频路径
        frame_idx: 使用哪一帧（默认中间帧）
        window_rect: 游戏画面窗口 (x, y, w, h)，若未提供则自动检测

    返回:
        RGBA uint8 numpy array (h, w, 4)，边框保留原色彩，窗口 alpha=0
    """
    if window_rect is None:
        window_rect = detect_window_region(ref_video_path)

    cap = cv2.VideoCapture(ref_video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if frame_idx is None:
        frame_idx = total_frames // 2

    cap.set(cv2.CAP_PROP_POS_FRAMES, min(frame_idx, total_frames - 1))
    ret, frame = cap.read()
    cap.release()

    if not ret:
        raise ValueError(f"无法读取参考视频帧 #{frame_idx}: {ref_video_path}")

    wx, wy, ww, wh = window_rect
    h, w = frame.shape[:2]

    # 创建 RGBA 图像
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, :3] = frame  # BGR → RGB (保存在前 3 通道，opencv 写 PNG 时处理)
    rgba[:, :, 3] = 255      # 默认完全不透明

    # 窗口区域 alpha = 0（透明）
    y1 = max(0, wy)
    y2 = min(h, wy + wh)
    x1 = max(0, wx)
    x2 = min(w, wx + ww)
    rgba[y1:y2, x1:x2, 3] = 0

    # 窗口边缘羽化过渡（向内 3px 渐变）
    feather_width = 3
    fy1 = max(0, wy - feather_width)
    fy2 = min(h, wy + wh + feather_width)
    fx1 = max(0, wx - feather_width)
    fx2 = min(w, wx + ww + feather_width)

    # 顶部过渡
    if wy > 0:
        for dy in range(feather_width):
            row = wy + dy
            if 0 <= row < h:
                alpha = int(255 * (1.0 - dy / feather_width))
                rgba[row, x1:x2, 3] = alpha

    # 底部过渡
    for dy in range(feather_width):
        row = wy + wh - 1 - dy
        if 0 <= row < h:
            alpha = int(255 * (1.0 - dy / feather_width))
            rgba[row, x1:x2, 3] = alpha

    # 左侧过渡
    if wx > 0:
        for dx in range(feather_width):
            col = wx + dx
            if 0 <= col < w:
                alpha = int(255 * (1.0 - dx / feather_width))
                rgba[y1:y2, col, 3] = np.minimum(rgba[y1:y2, col, 3], alpha)

    # 右侧过渡
    for dx in range(feather_width):
        col = wx + ww - 1 - dx
        if 0 <= col < w:
            alpha = int(255 * (1.0 - dx / feather_width))
            rgba[y1:y2, col, 3] = np.minimum(rgba[y1:y2, col, 3], alpha)

    # 窗口内部完全透明
    fy1 = wy + feather_width
    fy2 = wy + wh - feather_width
    fx1 = wx + feather_width
    fx2 = wx + ww - feather_width
    if fy1 < fy2 and fx1 < fx2:
        rgba[fy1:fy2, fx1:fx2, 3] = 0

    return rgba


def save_border_template(rgba: np.ndarray, output_path: str):
    """将 RGBA numpy array 保存为 PNG 文件"""
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    # OpenCV 以 BGR 顺序保存，需要转换
    bgra = np.zeros_like(rgba)
    bgra[:, :, 0] = rgba[:, :, 2]  # R→B
    bgra[:, :, 1] = rgba[:, :, 1]  # G→G
    bgra[:, :, 2] = rgba[:, :, 0]  # B→R
    bgra[:, :, 3] = rgba[:, :, 3]  # A→A
    cv2.imwrite(output_path, bgra)
    return output_path


import os
