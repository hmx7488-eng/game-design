"""
视频生成模块 — DashScope 原生异步 API

视频生成使用原生 DashScope API（非 OpenAI 兼容模式）：
1. POST /api/v1/services/aigc/video-generation/video-synthesis
   Header: X-DashScope-Async: enable
2. GET /api/v1/tasks/{task_id} 轮询结果

支持的模型:
  文生视频: wan2.5-t2v-preview, wan2.2-t2v-plus, wanx2.1-t2v-turbo
  图生视频: wan2.5-i2v-preview, wan2.2-i2v-plus
  首尾帧:   wan2.2-kf2v-flash
"""

import sys
import time

from .api import post, get


# ── 模型列表 ──────────────────────────────────────────

VIDEO_MODELS = {
    # 文生视频
    "wan2.5-t2v-preview": "文生视频 (推荐)",
    "wan2.2-t2v-plus": "文生视频 (专业)",
    "wanx2.1-t2v-turbo": "文生视频 (快速)",
    # 图生视频
    "wan2.5-i2v-preview": "图生视频 (推荐)",
    "wan2.2-i2v-plus": "图生视频 (专业)",
    "wan2.2-i2v-turbo": "图生视频 (快速)",
    # 首尾帧
    "wan2.2-kf2v-flash": "首尾帧生视频",
}


def list_models() -> dict:
    return VIDEO_MODELS


# ── API ───────────────────────────────────────────────

VIDEO_API = "/api/v1/services/aigc/video-generation/video-synthesis"


def create_video_task(
    prompt: str,
    model: str = "wan2.5-t2v-preview",
    size: str = "1280*720",
    duration: int = 5,
    negative_prompt: str = "",
    seed: int = None,
    ref_image_url: str = "",
) -> dict:
    """
    提交视频生成任务。

    参数:
        prompt:           文字描述
        model:            模型 ID
        size:             分辨率 (W*H)
        duration:         时长（秒）
        negative_prompt:  负向提示词
        seed:             随机种子
        ref_image_url:    参考图 URL（图生视频时使用）

    返回:
        { task_id, status: "PENDING" }
    """
    body = {
        "model": model,
        "input": {"prompt": prompt},
        "parameters": {
            "size": size,
            "duration": duration,
        },
    }
    if negative_prompt:
        body["parameters"]["negative_prompt"] = negative_prompt
    if seed is not None:
        body["parameters"]["seed"] = seed
    if ref_image_url:
        body["input"]["img_url"] = ref_image_url

    resp = post(
        VIDEO_API,
        json_body=body,
        extra_headers={"X-DashScope-Async": "enable"},
    )

    output = resp.get("output", {})
    return {
        "task_id": output.get("task_id", ""),
        "status": output.get("task_status", "PENDING"),
    }


def poll_video_task(task_id: str) -> dict:
    """
    查询视频任务状态。

    返回:
        { task_id, status, video_url?, error? }
    """
    resp = get(f"/api/v1/tasks/{task_id}")
    output = resp.get("output", {})

    result = {
        "task_id": output.get("task_id", task_id),
        "status": output.get("task_status", "UNKNOWN"),
    }

    if result["status"] == "SUCCEEDED":
        result["video_url"] = output.get("video_url", "")
        if not result["video_url"]:
            # fallback: try nested results
            results = output.get("results", {})
            result["video_url"] = results.get("video_url", "")
    elif result["status"] == "FAILED":
        result["error"] = output.get("message", output.get("code", "未知错误"))

    return result


def wait_for_video(
    task_id: str,
    poll_interval: int = 5,
    timeout: int = 600,
) -> dict:
    """
    轮询等待视频生成完成。

    进度信息输出到 stderr，结果返回 dict。

    返回:
        { task_id, status, video_url?, error?, elapsed_seconds }
    """
    start = time.time()
    dots = 0

    print(f"视频生成中 (task: {task_id})", file=sys.stderr)

    while True:
        elapsed = time.time() - start
        if elapsed > timeout:
            print(file=sys.stderr)
            return {
                "task_id": task_id,
                "status": "TIMEOUT",
                "error": f"超时 ({timeout}s)",
                "elapsed_seconds": round(elapsed, 1),
            }

        try:
            result = poll_video_task(task_id)
        except Exception as e:
            print(f"!{e}", end="", file=sys.stderr, flush=True)
            time.sleep(poll_interval * 2)
            continue

        if result["status"] in ("SUCCEEDED", "FAILED"):
            print(file=sys.stderr)
            result["elapsed_seconds"] = round(elapsed, 1)
            return result

        # 进度指示
        dots += 1
        print(".", end="", file=sys.stderr, flush=True)
        if dots % 60 == 0:
            print(f" {int(elapsed)}s", file=sys.stderr)

        time.sleep(poll_interval)
