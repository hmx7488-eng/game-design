"""
素材动画化模块 — 将静态素材 PNG 转为短视频片段

使用 wan2.5-i2v-preview 图生视频：
- 素材 PNG 作为首帧
- 每张变体图注入不同的动画变化，避免效果雷同
"""

import base64
import json
import os
import random
import sys
import time

import cv2
import numpy as np

from .videos import create_video_task, wait_for_video
from .download import download_files


# ── 动画变化库 ─────────────────────────────────────────

_ANIMATION_SPEEDS = ["快速", "缓慢", "弹性", "流畅", "急促", "舒缓"]
_ANIMATION_ENTRANCES = [
    "从画面左侧飞入", "从画面右侧滑入", "从上方坠落",
    "从下方弹起", "从中心向外扩散", "从边缘向中心汇聚",
    "旋转着放大出现", "淡入浮现",
]
_ANIMATION_EXITS = [
    "逐渐淡出", "缩小消失", "向上飘出", "向右侧滑出",
    "爆炸扩散消失", "粒子化消散",
]
_ANIMATION_EXTRAS = [
    "伴随金色粒子飘落", "伴随光晕脉冲", "伴随轻微抖动",
    "带有弹性回弹效果", "带有拖尾残影", "带有镜头光晕",
    "伴随火花四溅", "伴随烟雾扩散", "带有闪烁光效",
    "带有柔和发光边缘",
]


def _random_variation(index: int) -> str:
    """为第 index 个变体生成一组随机动画修饰（确定性，可复现）"""
    rng = random.Random(index * 137 + 42)
    parts = [rng.choice(_ANIMATION_SPEEDS), rng.choice(_ANIMATION_ENTRANCES)]
    if rng.random() > 0.4:
        parts.append(rng.choice(_ANIMATION_EXITS))
    parts.append(rng.choice(_ANIMATION_EXTRAS))
    return "，".join(parts)


# ── 图片编码 ──────────────────────────────────────────

def _image_to_data_url(image_path: str) -> str:
    """将图片转为 base64 JPEG data URL（避中文路径问题）"""
    if not os.path.isfile(image_path):
        print(f"错误：文件不存在: {image_path}", file=sys.stderr)
        return ""

    with open(image_path, "rb") as f:
        raw = f.read()

    img_array = np.frombuffer(raw, np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

    if img is not None:
        h, w = img.shape[:2]
        max_side = 512
        if max(h, w) > max_side:
            scale = max_side / max(h, w)
            img = cv2.resize(img, (int(w * scale), int(h * scale)))
        _, jpeg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 30])
        b64 = base64.b64encode(jpeg.tobytes()).decode()
        mime = "image/jpeg"
        kb = len(b64) / 1024
        print(f"  图片: {w}x{h} → {img.shape[1]}x{img.shape[0]}, data URL: {kb:.0f}KB", file=sys.stderr)
    else:
        ext = os.path.splitext(image_path)[1].lower()
        mime_map = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}
        mime = mime_map.get(ext.lstrip("."), "image/png")
        b64 = base64.b64encode(raw).decode()

    return f"data:{mime};base64,{b64}"


# ── 核心 ──────────────────────────────────────────────

def animate_one(
    image_path: str,
    animation_desc: str,
    output_dir: str = "",
    model: str = "wan2.5-i2v-preview",
    duration: int = 3,
    poll_interval: int = 5,
    timeout: int = 600,
    variant_index: int = 0,
) -> dict:
    """
    将一张素材图转为动画视频。

    参数:
        image_path:      素材 PNG 路径
        animation_desc:  基础动画描述
        variant_index:   变体序号（用于注入不同的动画变化）
        ...
    返回:
        { video_path, task_id, status, elapsed_seconds }
    """
    filename = os.path.splitext(os.path.basename(image_path))[0]
    output_dir = output_dir or os.path.dirname(image_path)
    os.makedirs(output_dir, exist_ok=True)

    # 1. 图片转 data URL
    print(f"  编码图片: {filename}", file=sys.stderr)
    data_url = _image_to_data_url(image_path)
    if not data_url:
        return {"status": "FAILED", "error": "图片编码失败"}

    # 2. 构建 prompt：基础描述 + 随机变化
    variation = _random_variation(variant_index)
    prompt = (
        f"{animation_desc}。具体动画：{variation}。"
        f"保持画面主体内容和布局完全不变，只添加动画运动效果。"
    )

    # 3. 提交视频任务
    print(f"  提交动画任务: {filename} (变体{variant_index})", file=sys.stderr)
    task = create_video_task(
        prompt=prompt,
        model=model,
        size="512*512",
        duration=duration,
        ref_image_url=data_url,
    )

    task_id = task.get("task_id", "")
    if not task_id:
        return {"status": "FAILED", "error": "未获取到 task_id"}

    # 4. 等待完成
    print(f"  等待动画生成 (task: {task_id})...", file=sys.stderr)
    result = wait_for_video(task_id, poll_interval=poll_interval, timeout=timeout)

    # 5. 下载
    if result["status"] == "SUCCEEDED" and result.get("video_url"):
        dl_result = download_files([result["video_url"]], output_dir=output_dir, prefix=filename)
        downloaded = dl_result.get("downloaded", [])
        result["video_path"] = downloaded[0] if downloaded else ""
    else:
        result["video_path"] = ""

    return result


def animate_material_batch(
    image_paths: list,
    animation_desc: str,
    output_dir: str = "",
    model: str = "wan2.5-i2v-preview",
) -> list:
    """
    为同一素材类型的多张变体图生成动画，每张注入不同的动画变化。

    返回: [{ video_path, task_id, status, ... }, ...]
    """
    results = []
    for i, path in enumerate(image_paths):
        print(f"\n  动画化 [{i+1}/{len(image_paths)}]", file=sys.stderr)
        result = animate_one(path, animation_desc, output_dir, model=model, variant_index=i)
        results.append(result)
        if i < len(image_paths) - 1:
            time.sleep(15)

    succeeded = sum(1 for r in results if r["status"] == "SUCCEEDED")
    print(f"\n  动画化完成: {succeeded}/{len(image_paths)} 成功", file=sys.stderr)
    return results
