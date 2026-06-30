"""
视频合成模块 v9 — 三层合成引擎 + 质量修复

三层模型：
  Layer 1 (底层): 游戏视频 (ex02.mp4) — 缩放到窗口尺寸，放置到边框透明窗
  Layer 2 (中层): 边框模板 (RGBA PNG) — 透明窗口露出游戏画面，边框保留原色彩
  Layer 3 (顶层): 动画素材 — 激进色键抠除 + alpha-aware混合，支持per-slot微调

v9 改进（边缘质量修复）：
  - chroma key 参数进一步收紧：bg_threshold 10→6, softness 30→20, hard_cutoff 0.12→0.06
  - morph 调整：erode 3→4（更强腐蚀切边缘暗色）, dilate 5→3（减轻方形外扩）
  - ⭐ feather 管道重排：先 resize alpha 到展示分辨率，再做 feather + 边缘腐蚀（旧方案在 1440px 原生分辨率 feather 再缩放到 150px 后 <1px = 完全无效）
  - 新增 edge_shrink：对 display alpha 做腐蚀，切掉残留方形轮廓
  - 边框切换：border_ai_v1.png → border_v3_frame120.png（原参考视频提取，风格匹配）

保留的 v6/v7 功能：
  - _feather_alpha() — 边缘柔化
  - _calc_fade() — ease 曲线淡入淡出
  - MaterialPlayer — 循环播放 + FPS 转换
  - _detect_window_from_alpha() — 从边框 PNG alpha 通道自动检测窗口
"""

import json
import math
import os
import random
import sys

import cv2
import numpy as np


# ═══════════════════════════════════════════════════════════════
# 色键抠除（保留自 v6）
# ═══════════════════════════════════════════════════════════════

def _adaptive_chroma_key(frame: np.ndarray,
                         sample_ratio: float = 0.06,
                         bg_threshold: float = 6.0,
                         softness: float = 20.0,
                         bg_color=None,
                         hard_cutoff: float = 0.06,
                         morph_erode: int = 4,
                         morph_dilate: int = 3) -> np.ndarray:
    """
    自适应背景色检测 + alpha 生成（v8 硬化版）。

    相比 v7 改进：
    - bg_threshold 20→10, softness 60→30 — 更激进地判为背景
    - hard_cutoff — alpha 低于此值的像素直接清零，消除暗影残留
    - morph_erode/dilate — 形态学清理：先腐蚀去噪点，再膨胀恢复主体
    - 最后轻微高斯柔化消除 morph 锯齿

    若 bg_color 指定（如 (0,0,0)），直接使用；否则采样四角+四边像素中位数。
    返回 (h, w) float32 alpha 0~1。
    """
    if bg_color is not None:
        bg = np.array(bg_color, dtype=np.float32)
    else:
        h, w = frame.shape[:2]
        margin = max(int(min(h, w) * sample_ratio), 8)

        parts = [
            frame[0:margin, :],
            frame[-margin:, :],
            frame[:, 0:margin],
            frame[:, -margin:],
            frame[0:margin, 0:margin],
            frame[0:margin, -margin:],
            frame[-margin:, 0:margin],
            frame[-margin:, -margin:],
        ]
        samples = np.concatenate([p.reshape(-1, 3) for p in parts], axis=0).astype(np.float32)
        bg = np.median(samples, axis=0)

    diff = frame.astype(np.float32) - bg
    dist = np.sqrt(np.sum(diff * diff, axis=2))

    alpha = np.clip((dist - bg_threshold) / max(softness, 1.0), 0.0, 1.0)

    # ── 硬截断：低于 cutoff 的像素直接清零 ──
    if hard_cutoff > 0:
        alpha[alpha < hard_cutoff] = 0.0

    # ── 形态学清理：先腐蚀去噪点，再膨胀恢复主体 ──
    if morph_erode > 0 or morph_dilate > 0:
        alpha_u8 = (alpha * 255).astype(np.uint8)
        if morph_erode > 0:
            kernel_e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (morph_erode, morph_erode))
            alpha_u8 = cv2.erode(alpha_u8, kernel_e, iterations=1)
        if morph_dilate > 0:
            kernel_d = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (morph_dilate, morph_dilate))
            alpha_u8 = cv2.dilate(alpha_u8, kernel_d, iterations=2)
        alpha = alpha_u8.astype(np.float32) / 255.0
        # 轻微柔化 morph 产生的锯齿
        alpha = cv2.GaussianBlur(alpha, (3, 3), 0)

    return alpha.astype(np.float32)


def _feather_alpha(alpha: np.ndarray, blur_ksize: int = 0) -> np.ndarray:
    """对 alpha 通道做高斯模糊，柔化素材边缘。"""
    if blur_ksize <= 1:
        return alpha
    k = blur_ksize if blur_ksize % 2 == 1 else blur_ksize + 1
    return cv2.GaussianBlur(alpha, (k, k), 0)


def _soft_edge_mask(h: int, w: int, margin_ratio: float = 0.12) -> np.ndarray:
    """
    生成几何软边遮罩：从矩形边缘向内渐变，消除素材的方形轮廓感。

    对每条边生成 linear ramp（0→1），然后取 min（四条边中最严格的）。
    返回 (h, w) float32，1.0=完全保留，0.0=完全透明。
    """
    margin = max(3, int(min(h, w) * margin_ratio))
    mask = np.ones((h, w), dtype=np.float32)

    # 上边渐变
    for i in range(min(margin, h)):
        mask[i, :] = np.minimum(mask[i, :], i / margin)
    # 下边渐变
    for i in range(min(margin, h)):
        mask[h - 1 - i, :] = np.minimum(mask[h - 1 - i, :], i / margin)
    # 左边渐变
    for i in range(min(margin, w)):
        mask[:, i] = np.minimum(mask[:, i], i / margin)
    # 右边渐变
    for i in range(min(margin, w)):
        mask[:, w - 1 - i] = np.minimum(mask[:, w - 1 - i], i / margin)

    return mask


# ═══════════════════════════════════════════════════════════════
# 融合引擎（保留自 v6）
# ═══════════════════════════════════════════════════════════════

def _screen_blend(bg: np.ndarray, fg: np.ndarray,
                  x: int, y: int, ow: int, oh: int,
                  strength: float = 0.85,
                  alpha_mask: np.ndarray = None) -> np.ndarray:
    """Screen/Additive 混合：亮色穿透，暗色自然消失。适合光效/粒子。
    若提供 alpha_mask，用 per-pixel alpha 加权，透明像素不影响背景。"""
    bh, bw = bg.shape[:2]
    if x < 0: ow += x; x = 0
    if y < 0: oh += y; y = 0
    if x + ow > bw: ow = bw - x
    if y + oh > bh: oh = bh - y
    if ow <= 0 or oh <= 0:
        return bg

    fg_resized = cv2.resize(fg, (ow, oh))
    fg_float = fg_resized.astype(np.float32) / 255.0
    bg_roi = bg[y:y+oh, x:x+ow].astype(np.float32) / 255.0

    if alpha_mask is not None:
        a_resized = cv2.resize(alpha_mask, (ow, oh))
        a_3ch = np.dstack([a_resized, a_resized, a_resized])
        eff = a_3ch * strength
        result = 1.0 - (1.0 - bg_roi) * (1.0 - fg_float * eff)
    else:
        fg_weighted = fg_float * strength
        result = 1.0 - (1.0 - bg_roi) * (1.0 - fg_weighted)

    bg[y:y+oh, x:x+ow] = np.clip(result * 255, 0, 255).astype(np.uint8)
    return bg


def _normal_blend(bg: np.ndarray, fg: np.ndarray,
                  x: int, y: int, ow: int, oh: int,
                  strength: float = 0.9,
                  alpha_mask: np.ndarray = None) -> np.ndarray:
    """Normal 混合：直接 alpha 叠加。适合文字标题。
    若提供 alpha_mask，用 per-pixel alpha 加权 — 透明像素完全不影响背景。"""
    bh, bw = bg.shape[:2]
    if x < 0: ow += x; x = 0
    if y < 0: oh += y; y = 0
    if x + ow > bw: ow = bw - x
    if y + oh > bh: oh = bh - y
    if ow <= 0 or oh <= 0:
        return bg

    fg_resized = cv2.resize(fg, (ow, oh))
    fg_float = fg_resized.astype(np.float32)
    bg_roi = bg[y:y+oh, x:x+ow].astype(np.float32)

    if alpha_mask is not None:
        a_resized = cv2.resize(alpha_mask, (ow, oh))
        a_3ch = np.dstack([a_resized, a_resized, a_resized])
        eff = a_3ch * strength
        result = bg_roi * (1.0 - eff) + fg_float * eff
    else:
        result = bg_roi * (1.0 - strength) + fg_float * strength

    bg[y:y+oh, x:x+ow] = np.clip(result, 0, 255).astype(np.uint8)
    return bg


def _overlay_blend(bg: np.ndarray, fg: np.ndarray,
                   x: int, y: int, ow: int, oh: int,
                   strength: float = 0.8,
                   alpha_mask: np.ndarray = None) -> np.ndarray:
    """Overlay 混合：亮处更亮暗处更暗。适合贴纸图标。
    若提供 alpha_mask，用 per-pixel alpha 加权。"""
    bh, bw = bg.shape[:2]
    if x < 0: ow += x; x = 0
    if y < 0: oh += y; y = 0
    if x + ow > bw: ow = bw - x
    if y + oh > bh: oh = bh - y
    if ow <= 0 or oh <= 0:
        return bg

    fg_resized = cv2.resize(fg, (ow, oh))
    fg_float = fg_resized.astype(np.float32) / 255.0
    bg_roi = bg[y:y+oh, x:x+ow].astype(np.float32) / 255.0

    mask = bg_roi < 0.5
    overlay = np.zeros_like(bg_roi)
    overlay[mask] = 2.0 * bg_roi[mask] * fg_float[mask]
    overlay[~mask] = 1.0 - 2.0 * (1.0 - bg_roi[~mask]) * (1.0 - fg_float[~mask])

    if alpha_mask is not None:
        a_resized = cv2.resize(alpha_mask, (ow, oh))
        a_3ch = np.dstack([a_resized, a_resized, a_resized])
        eff = a_3ch * strength
        result = bg_roi * (1.0 - eff) + overlay * eff
    else:
        result = bg_roi * (1.0 - strength) + overlay * strength

    bg[y:y+oh, x:x+ow] = np.clip(result * 255, 0, 255).astype(np.uint8)
    return bg


def _soft_light_blend(bg: np.ndarray, fg: np.ndarray,
                      x: int, y: int, ow: int, oh: int,
                      strength: float = 0.5,
                      alpha_mask: np.ndarray = None) -> np.ndarray:
    """Soft Light 混合：柔和色调叠加。适合全屏蒙层。
    若提供 alpha_mask，用 per-pixel alpha 加权。"""
    bh, bw = bg.shape[:2]
    if x < 0: ow += x; x = 0
    if y < 0: oh += y; y = 0
    if x + ow > bw: ow = bw - x
    if y + oh > bh: oh = bh - y
    if ow <= 0 or oh <= 0:
        return bg

    fg_resized = cv2.resize(fg, (ow, oh))
    fg_float = fg_resized.astype(np.float32) / 255.0
    bg_roi = bg[y:y+oh, x:x+ow].astype(np.float32) / 255.0

    fg_gray = np.mean(fg_float, axis=2, keepdims=True)
    lighten_2d = (fg_gray > 0.5)[:, :, 0]
    soft = np.zeros_like(bg_roi)
    soft[lighten_2d] = (bg_roi[lighten_2d]
                        + (fg_float[lighten_2d] - bg_roi[lighten_2d]) * 0.5)
    soft[~lighten_2d] = (bg_roi[~lighten_2d]
                         * (1.0 - (0.5 - fg_gray[~lighten_2d]) * 0.8))

    if alpha_mask is not None:
        a_resized = cv2.resize(alpha_mask, (ow, oh))
        a_3ch = np.dstack([a_resized, a_resized, a_resized])
        eff = a_3ch * strength
        result = bg_roi * (1.0 - eff) + soft * eff
    else:
        result = bg_roi * (1.0 - strength) + soft * strength

    bg[y:y+oh, x:x+ow] = np.clip(result * 255, 0, 255).astype(np.uint8)
    return bg


_BLEND_FUNCS = {
    "screen":     _screen_blend,
    "normal":     _normal_blend,
    "overlay":    _overlay_blend,
    "soft_light": _soft_light_blend,
}


def _blend_frame(bg: np.ndarray, fg: np.ndarray,
                 x: int, y: int, ow: int, oh: int,
                 strength: float, blend_mode: str,
                 alpha_mask: np.ndarray = None) -> np.ndarray:
    blend_func = _BLEND_FUNCS.get(blend_mode, _screen_blend)
    return blend_func(bg, fg, x, y, ow, oh, strength, alpha_mask=alpha_mask)


def _calc_fade(current_t: float, start_t: float, end_t: float,
               fade_in: float = 0.3, fade_out: float = 0.4) -> float:
    """计算入场淡入 / 出场淡出的倍率 (0~1)，带 ease 曲线"""
    if current_t < start_t or current_t > end_t:
        return 0.0
    if fade_in > 0 and current_t < start_t + fade_in:
        raw = (current_t - start_t) / fade_in
        return 1.0 - (1.0 - raw) ** 3
    if fade_out > 0 and current_t > end_t - fade_out:
        raw = (end_t - current_t) / fade_out
        return raw ** 3
    return 1.0


# ═══════════════════════════════════════════════════════════════
# Region-based 定位（v7 新增）
# ═══════════════════════════════════════════════════════════════

def _parse_region(region: str, bw: int, bh: int, ow: int, oh: int,
                  game_window: tuple,
                  offset_x: int = 0, offset_y: int = 0) -> tuple:
    """
    将区域名称映射为素材的像素坐标 (x, y)。

    region 枚举：
      top-bar, bottom-bar, left-strip, right-strip
      window-center, window-top-left, window-top-right,
      window-bottom-left, window-bottom-right

    game_window: (x, y, w, h) — 游戏画面在帧中的矩形区域
    offset_x, offset_y: per-slot 微调偏移（像素）
    """
    wx, wy, ww, wh = game_window
    m = 12  # 安全边距

    positions = {
        # ── 边框区域 ──
        "top-bar":          ((bw - ow) // 2, max(m, (wy - oh) // 2)),
        "bottom-bar":       ((bw - ow) // 2, wy + wh + max(m, (bh - wy - wh - oh) // 2)),
        "left-strip":       (max(m, (wx - ow) // 2), (bh - oh) // 2),
        "right-strip":      (min(bw - ow - m, wx + ww + max(m, (bw - wx - ww - ow) // 2)), (bh - oh) // 2),

        # ── 游戏窗口区域 ──
        "window-center":        (wx + (ww - ow) // 2, wy + (wh - oh) // 2),
        "window-top-left":      (wx + m, wy + m),
        "window-top-right":     (wx + ww - ow - m, wy + m),
        "window-bottom-left":   (wx + m, wy + wh - oh - m),
        "window-bottom-right":  (wx + ww - ow - m, wy + wh - oh - m),
    }
    x, y = positions.get(region, positions["window-center"])
    return (x + offset_x, y + offset_y)


# ═══════════════════════════════════════════════════════════════
# 窗口检测（从边框 PNG alpha 通道）
# ═══════════════════════════════════════════════════════════════

def _detect_window_from_alpha(rgba: np.ndarray) -> tuple:
    """
    从 RGBA 边框模板的 alpha 通道自动检测游戏窗口位置。
    窗口区域 alpha=0（透明），边框区域 alpha=255（不透明）。

    返回 (x, y, w, h) — 游戏窗口矩形。
    """
    alpha = rgba[:, :, 3].astype(np.float64)
    h, w = alpha.shape

    row_mean = alpha.mean(axis=1)
    col_mean = alpha.mean(axis=0)

    threshold = 128.0
    transparent_rows = np.where(row_mean < threshold)[0]
    transparent_cols = np.where(col_mean < threshold)[0]

    if len(transparent_rows) == 0 or len(transparent_cols) == 0:
        # 没有透明区域 → 整个帧是游戏窗口（无边框）
        return (0, 0, w, h)

    y = int(transparent_rows[0])
    h_end = int(transparent_rows[-1] + 1)
    x = int(transparent_cols[0])
    w_end = int(transparent_cols[-1] + 1)

    return (x, y, w_end - x, h_end - y)


# ═══════════════════════════════════════════════════════════════
# 素材池加载（保留自 v6）
# ═══════════════════════════════════════════════════════════════

def _load_material_pool(materials_dir: str, material_type: str,
                        category_filter: str = "") -> list:
    """加载素材池中的视频文件列表"""
    pool_dir = os.path.join(materials_dir, f"{material_type}s")
    if not os.path.isdir(pool_dir):
        return []
    if category_filter:
        candidates = [d for d in os.listdir(pool_dir)
                      if category_filter.lower() in d.lower()]
    else:
        candidates = [d for d in os.listdir(pool_dir)
                      if os.path.isdir(os.path.join(pool_dir, d))]
    videos = []
    for d in candidates:
        for sub in ["animated", ""]:
            sub_dir = os.path.join(pool_dir, d, sub) if sub else os.path.join(pool_dir, d)
            if os.path.isdir(sub_dir):
                for f in sorted(os.listdir(sub_dir)):
                    if f.endswith(".mp4"):
                        videos.append(os.path.join(sub_dir, f))
    return videos


class MaterialPlayer:
    """素材播放器：支持循环播放 + FPS 转换（保留自 v6）"""

    def __init__(self, path: str, target_fps: float = None, loop: bool = True):
        self.cap = cv2.VideoCapture(path)
        self.native_fps = self.cap.get(cv2.CAP_PROP_FPS)
        if self.native_fps <= 0:
            self.native_fps = 24.0
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.target_fps = target_fps or self.native_fps
        if self.target_fps <= 0:
            self.target_fps = 24.0
        self.loop = loop
        self.last_frame = None
        self.ended = False
        self._target_idx = 0
        self._native_pos = -1

    def read(self):
        """返回 (ok, frame)。按目标 FPS 计算应显示的原生帧索引。"""
        if self.ended:
            return (True, self.last_frame.copy()) if self.last_frame is not None else (False, None)

        desired = int(self._target_idx * self.native_fps / self.target_fps)
        if self.total_frames > 0:
            if self.loop:
                desired = desired % self.total_frames
            elif desired >= self.total_frames:
                self.ended = True
                return (True, self.last_frame.copy()) if self.last_frame is not None else (False, None)

        self._target_idx += 1

        if desired < self._native_pos:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self._native_pos = -1

        while self._native_pos < desired:
            ret, frame = self.cap.read()
            if ret:
                self.last_frame = frame.copy()
                self._native_pos += 1
            elif self.loop and self.total_frames > 0:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                self._native_pos = -1
            else:
                self.ended = True
                break

        return (True, self.last_frame.copy()) if self.last_frame is not None else (False, None)

    def release(self):
        self.cap.release()


# ═══════════════════════════════════════════════════════════════
# 三层合成管线（v7 重写）
# ═══════════════════════════════════════════════════════════════

def compose(game_video_path: str,
            border_template_path: str,
            template: dict,
            materials_dir: str,
            output_path: str,
            seed: int = None) -> str:
    """
    三层合成引擎 v7。

    参数:
        game_video_path:  原始游戏视频路径 (如 ex02.mp4)
        border_template_path: 边框 RGBA PNG 路径（窗口区域透明）
        template:         素材时序/定位模板 dict
        materials_dir:    素材根目录
        output_path:      输出视频路径
        seed:             随机种子

    返回:
        输出文件路径，失败返回空字符串
    """
    if seed is not None:
        random.seed(seed)

    # ── 1. 加载边框模板（静态 RGBA PNG） ──
    border_bgra = cv2.imread(border_template_path, cv2.IMREAD_UNCHANGED)
    if border_bgra is None or border_bgra.shape[2] < 4:
        raise ValueError(f"边框模板不是 RGBA PNG: {border_template_path}")

    # 全程保持 BGR（与游戏视频帧一致），不做 R↔B 转换
    bh, bw = border_bgra.shape[:2]
    border_rgb = border_bgra[:, :, :3].astype(np.float32)
    border_alpha = border_bgra[:, :, 3].astype(np.float32) / 255.0
    border_alpha_3ch = np.dstack([border_alpha, border_alpha, border_alpha])

    # ── 2. 确定游戏窗口 ──
    game_window = template.get("game_window")
    if game_window:
        wx, wy, ww, wh = (game_window["x"], game_window["y"],
                          game_window["width"], game_window["height"])
    else:
        wx, wy, ww, wh = _detect_window_from_alpha(border_bgra)
    print(f"游戏窗口: x={wx} y={wy} w={ww} h={wh}", file=sys.stderr)

    # ── 3. 打开游戏视频 ──
    game_cap = cv2.VideoCapture(game_video_path)
    if not game_cap.isOpened():
        return ""
    game_fps = game_cap.get(cv2.CAP_PROP_FPS)
    if game_fps <= 0:
        game_fps = 30.0
    game_total_frames = int(game_cap.get(cv2.CAP_PROP_FRAME_COUNT))
    game_duration = game_total_frames / game_fps

    # ── 4. 确定输出参数 ──
    template_duration = template.get("duration", game_duration)
    output_fps = template.get("fps", 30.0)
    total_frames = int(template_duration * output_fps)
    canvas_size = template.get("canvas", {"width": bw, "height": bh})
    cw, ch = canvas_size["width"], canvas_size["height"]

    print(f"画布: {cw}x{ch} {output_fps:.0f}fps {template_duration:.1f}s "
          f"({total_frames}帧)", file=sys.stderr)

    # ── 5. 准备素材 slot ──
    slots = template.get("slots", [])
    material_pools = {}
    players = {}

    for slot in slots:
        mtype = slot.get("material_type", "")
        cf = slot.get("category_filter", "")
        key = f"{mtype}:{cf}"
        if key not in material_pools:
            material_pools[key] = _load_material_pool(materials_dir, mtype, cf)
        pool = material_pools[key]
        if pool:
            chosen = random.choice(pool)
            players[id(slot)] = MaterialPlayer(chosen, target_fps=output_fps, loop=True)
            print(f"  {slot['name']}: {os.path.basename(chosen)}", file=sys.stderr)
        else:
            print(f"  {slot['name']}: ⚠ 无可用素材", file=sys.stderr)

    print(f"slots: {len(slots)} 个", file=sys.stderr)
    for s in slots:
        region = s.get("region", "window-center")
        print(f"  {s['name']}: region={region} @{s.get('start_time',0):.1f}s "
              f"×{s.get('duration',3):.1f}s "
              f"scale={s.get('scale',0.5)} alpha={s.get('alpha',0.9)} "
              f"blend={s.get('blend_mode','screen')}", file=sys.stderr)

    # ── 6. 逐帧合成 ──
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, output_fps, (cw, ch))

    # 游戏视频当前帧索引（按游戏 FPS 计算）
    game_frame_idx = 0

    for frame_idx in range(total_frames):
        current_time = frame_idx / output_fps

        # ── Layer 1: 读取游戏视频帧 ──
        # 按游戏 FPS 换算，超出则循环
        game_pos = int(current_time * game_fps) % max(game_total_frames, 1)
        game_cap.set(cv2.CAP_PROP_POS_FRAMES, game_pos)
        ret, game_frame = game_cap.read()
        if not ret:
            # fallback: seek to start
            game_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, game_frame = game_cap.read()
            if not ret:
                game_frame = np.zeros((wh, ww, 3), dtype=np.uint8)

        # 缩放到窗口尺寸
        game_resized = cv2.resize(game_frame, (ww, wh))

        # ── Layer 2: 将游戏画面放入边框模板 ──
        # 创建全零画布
        canvas_game = np.zeros((ch, cw, 3), dtype=np.float32)
        y1, y2 = wy, wy + wh
        x1, x2 = wx, wx + ww
        canvas_game[y1:y2, x1:x2] = game_resized.astype(np.float32)

        # 边框 alpha 合成: result = border_rgb * alpha + game * (1 - alpha)
        framed = border_rgb * border_alpha_3ch + canvas_game * (1.0 - border_alpha_3ch)
        framed = np.clip(framed, 0, 255).astype(np.uint8)

        # ── Layer 3: 叠加动画素材 ──
        for slot in slots:
            player = players.get(id(slot))
            if not player:
                continue

            start_t = slot.get("start_time", 0)
            end_t = start_t + slot.get("duration", 3)

            fade = _calc_fade(current_time, start_t, end_t)
            if fade <= 0:
                continue

            mat_ret, mat_frame = player.read()
            if mat_frame is None:
                continue

            # 色键抠除（黑底素材）— v9 激进参数
            alpha = _adaptive_chroma_key(mat_frame, bg_color=(0, 0, 0),
                                          bg_threshold=6, softness=20,
                                          hard_cutoff=0.06,
                                          morph_erode=4, morph_dilate=3)

            # 定位：先算展示尺寸（feather 必须在展示分辨率做才有效）
            mat_h, mat_w = mat_frame.shape[:2]
            scale = slot.get("scale", 0.5)
            ow, oh = int(mat_w * scale), int(mat_h * scale)
            region = slot.get("region", "window-center")
            ox = slot.get("offset_x", 0)
            oy = slot.get("offset_y", 0)
            x, y = _parse_region(region, cw, ch, ow, oh, (wx, wy, ww, wh), ox, oy)

            # Alpha resize → feather 在展示分辨率做才有效（v9 修复）
            # 旧方案在 1440px 原生分辨率 feather 7px，缩放到 150px 后 <1px = 无效
            alpha_display = cv2.resize(alpha, (ow, oh))
            feather = template.get("feather", 5)
            if feather > 0:
                feather_ksize = max(3, int(feather * 3))  # 展示分辨率用更大 kernel
                if feather_ksize % 2 == 0:
                    feather_ksize += 1
                alpha_display = cv2.GaussianBlur(alpha_display, (feather_ksize, feather_ksize), 0)
            # 额外边缘腐蚀：从 alpha 边缘向内收缩，切除残留方形轮廓
            edge_shrink = template.get("edge_shrink", 1)
            if edge_shrink > 0:
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (edge_shrink * 2 + 1, edge_shrink * 2 + 1))
                alpha_display = cv2.erode(alpha_display, kernel, iterations=1)

            # 几何软边遮罩：无论内容形状，边缘强制渐变柔化（消除方形轮廓）
            soft_edge = template.get("soft_edge", 0.06)
            if soft_edge > 0:
                edge_mask = _soft_edge_mask(oh, ow, margin_ratio=soft_edge)
                alpha_display = alpha_display * edge_mask

            # Alpha-aware 融合 — 传递原始帧 + 展示分辨率的 alpha_mask
            # 不再预乘 alpha（旧方案会引入黑色像素污染背景）
            base_strength = slot.get("alpha", 0.9)
            blend_mode = slot.get("blend_mode", "screen")
            effective = base_strength * fade
            framed = _blend_frame(framed, mat_frame.astype(np.float32), x, y, ow, oh,
                                  strength=effective, blend_mode=blend_mode,
                                  alpha_mask=alpha_display)

        out.write(framed)

    # ── 7. 清理 ──
    game_cap.release()
    for p in players.values():
        p.release()
    out.release()

    if total_frames == 0:
        if os.path.exists(output_path):
            os.remove(output_path)
        return ""

    size_mb = os.path.getsize(output_path) / 1024 / 1024
    print(f"完成: {output_path} {total_frames}帧 {size_mb:.1f}MB", file=sys.stderr)
    return output_path


# ═══════════════════════════════════════════════════════════════
# 批量合成
# ═══════════════════════════════════════════════════════════════

def batch_compose(game_video_path: str,
                  border_template_path: str,
                  template: dict,
                  materials_dir: str,
                  output_dir: str,
                  count: int = 5) -> list:
    """批量合成多条广告变体（不同随机 seed → 不同素材选择）"""
    os.makedirs(output_dir, exist_ok=True)
    results = []
    for i in range(count):
        out_path = os.path.join(output_dir, f"ad_variant_{i+1:03d}.mp4")
        print(f"\n[{i+1}/{count}]", file=sys.stderr)
        r = compose(game_video_path, border_template_path, template, materials_dir,
                     out_path, seed=i * 137)
        if r:
            results.append(r)
    return results
