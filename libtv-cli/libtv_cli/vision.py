"""
视频理解模块 — 使用 qwen-vl-max 分析广告视频中的叠加素材

通过抽取视频关键帧（opencv），以图片形式发送给 qwen-vl-max 分析。
避免直接传输大视频文件（防火墙限制）。
"""

import base64
import json
import os
import sys

import cv2
import numpy as np

from .api import post

MULTIMODAL_API = "/api/v1/services/aigc/multimodal-generation/generation"

ANALYSIS_SYSTEM_PROMPT = "你是一个游戏广告视频素材分析专家。"

ANALYSIS_USER_PROMPT = """以上是按时间顺序排列的一段游戏广告视频的关键帧截图。请综合分析全部帧，识别视频中**叠加在游戏画面之上**的所有素材元素（忽略游戏画面本身）。

对每种素材，输出：
- type: 素材类型（effect特效 / text_animation文字动画 / sticker贴纸边框 / transition转场 / overlay蒙层 / other其他）
- name: 简短命名（中文）
- style_description: 视觉风格的自然语言描述（50-100字），要足够详细，让 AI 能根据这个描述生成出风格一致的新素材
- position: 在画面中的位置
- animation: 动画效果描述（根据多帧之间的变化推断）
- color_palette: 主色调
- count_suggestion: 建议生成多少个变体（1-20）

输出严格 JSON 格式，不要 markdown 代码块，不要额外文字。

格式：{"materials": [...], "overall_style": "整体风格概括"}

JSON:"""

MAX_FRAMES = 8         # 最多抽 8 帧
JPEG_QUALITY = 75      # JPEG 压缩质量（平衡大小和质量）


# ── 帧提取 ────────────────────────────────────────────

def _extract_frames(video_path: str, max_frames: int = MAX_FRAMES) -> list:
    """
    从视频中均匀抽取关键帧，返回 base64 data URL 列表。
    每帧编码为 JPEG 以控制大小（~30-80KB/帧）。
    """
    if not os.path.isfile(video_path):
        print(f"错误：文件不存在: {video_path}", file=sys.stderr)
        sys.exit(1)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"错误：无法打开视频: {video_path}", file=sys.stderr)
        sys.exit(1)

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    duration = total_frames / fps if fps > 0 else 0

    print(
        f"视频: {total_frames} 帧, {fps:.0f} fps, {duration:.1f}秒",
        file=sys.stderr,
    )

    # 确定抽取帧数
    n_frames = min(max_frames, total_frames)
    if n_frames <= 1:
        n_frames = 1

    # 均匀选择帧索引
    indices = np.linspace(0, total_frames - 1, n_frames, dtype=int)

    frames = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret:
            continue

        # 压缩为 JPEG 并 base64 编码
        _, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
        b64 = base64.b64encode(jpeg.tobytes()).decode("utf-8")
        data_url = f"data:image/jpeg;base64,{b64}"
        frames.append(data_url)

    cap.release()

    total_kb = sum(len(f) for f in frames) / 1024
    print(
        f"抽取 {len(frames)} 帧，总大小 {total_kb:.0f}KB "
        f"(每帧 ~{total_kb/len(frames):.0f}KB)",
        file=sys.stderr,
    )

    return frames


# ── 分析 ──────────────────────────────────────────────

def _parse_response(content: str) -> dict:
    """从模型回复中提取 JSON"""
    content = content.strip()
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(lines[1:-1])
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {"materials": [], "overall_style": "", "raw_response": content}


def _call_vision_api(model: str, image_urls: list, prompt: str, max_tokens: int = 4096) -> dict:
    """
    调用 multimodal API，发送多张图片 + 文本 prompt。
    """
    # 构建消息内容: 每张图 + 最后附上文本
    content_parts = []
    for url in image_urls:
        content_parts.append({"image": url})
    content_parts.append({"text": prompt})

    body = {
        "model": model,
        "input": {
            "messages": [
                {"role": "system", "content": [{"text": ANALYSIS_SYSTEM_PROMPT}]},
                {"role": "user", "content": content_parts},
            ]
        },
        "parameters": {"temperature": 0.1, "max_tokens": max_tokens},
    }

    resp = post(MULTIMODAL_API, body)

    output = resp.get("output", {})
    choices = output.get("choices", [])
    if not choices:
        print("错误：模型未返回内容", file=sys.stderr)
        return {"materials": [], "overall_style": ""}

    content = ""
    for item in choices[0].get("message", {}).get("content", []):
        if "text" in item:
            content += item["text"]

    return _parse_response(content)


def analyze_video(video_path: str, model: str = "qwen-vl-max") -> dict:
    """
    分析广告视频：抽帧 → 图片分析 → 返回素材描述。

    参数:
        video_path: 视频文件路径
        model:      视觉模型（默认 qwen-vl-max）

    返回:
        { materials: [...], overall_style: "..." }
    """
    # Step 1: 抽帧
    print(f"正在抽取视频关键帧...", file=sys.stderr)
    frames = _extract_frames(video_path)

    # Step 2: 分析
    print(f"正在分析素材 (模型: {model}, {len(frames)} 帧)...", file=sys.stderr)
    result = _call_vision_api(model, frames, ANALYSIS_USER_PROMPT)

    if "raw_response" in result:
        print(f"警告：模型未返回有效 JSON", file=sys.stderr)

    materials = result.get("materials", [])
    overall = result.get("overall_style", "")

    print(
        f"分析完成：识别到 {len(materials)} 类素材，整体风格：{overall}",
        file=sys.stderr,
    )
    for m in materials:
        print(
            f"  - [{m.get('type')}] {m.get('name')} "
            f"(建议生成 {m.get('count_suggestion', 5)} 个)",
            file=sys.stderr,
        )

    return result


def analyze_video_from_url(video_url: str, model: str = "qwen-vl-max") -> dict:
    """
    通过 URL 分析视频（保留接口，内部用单张图模式）。
    注意：此函数假设 URL 指向单帧图片/视频截图。
    """
    print(f"正在分析 (模型: {model})...", file=sys.stderr)
    result = _call_vision_api(model, [video_url], ANALYSIS_USER_PROMPT)

    materials = result.get("materials", [])
    print(
        f"分析完成：识别到 {len(materials)} 类素材，"
        f"整体风格：{result.get('overall_style', '')}",
        file=sys.stderr,
    )
    return result
