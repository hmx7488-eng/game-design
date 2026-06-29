"""
全流程编排服务 — remix → compose
"""
import asyncio
import os
import sys
import json
import traceback

LIBTV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "libtv-cli")
if LIBTV_PATH not in sys.path:
    sys.path.insert(0, LIBTV_PATH)

from libtv_cli.vision import analyze_video
from libtv_cli.remix import remix
from libtv_cli.compose import compose

from ..config import settings
from ..task_manager import task_manager
from ..services.compose_service import run_compose


async def run_full_pipeline(task_id: str, video_path: str, ref_video_path: str,
                             config: dict):
    """
    执行完整的 remix → compose 流程，通过 WebSocket 推送进度。

    config 可以包含:
      - image_model (默认 qwen-image-2.0-pro)
      - image_size (默认 1024*1024)
      - animate (bool, 默认 False)
      - animate_model (默认 wan2.5-i2v-preview)
      - template_path (模板 JSON 路径, 可选)
      - border_path (边框 PNG 路径, 可选)
    """
    try:
        task_manager.update_task(task_id, status="running", phase="analyze",
                                 progress=0.05, progress_message="正在分析参考视频...")
        await task_manager.broadcast(task_id, {
            "event": "phase", "phase": "analyze",
            "progress": 5, "message": "正在分析参考视频..."
        })

        # ── Step 1: 分析参考视频 ──
        analysis = analyze_video(
            ref_video_path,
            model=config.get("vision_model", "qwen-vl-max"),
        )
        await task_manager.broadcast(task_id, {
            "event": "phase", "phase": "generate",
            "progress": 20, "message": f"识别到 {len(analysis.get('materials', []))} 类素材，开始生成..."
        })

        # ── Step 2: 生成素材 ──
        task_manager.update_task(task_id, phase="generate", progress=0.2,
                                 progress_message="正在生成AI素材...")
        await asyncio.sleep(0.1)

        output_dir = os.path.join(settings.img_dir, "materials_output_v3")
        remix_result = remix(
            video_path=video_path,
            output_dir=output_dir,
            vision_model=config.get("vision_model", "qwen-vl-max"),
            image_model=config.get("image_model", "qwen-image-2.0-pro"),
            image_size=config.get("image_size", "1024*1024"),
            animate=config.get("animate", False),
            animate_model=config.get("animate_model", "wan2.5-i2v-preview"),
        )

        materials_count = remix_result.get("materials_count", 0)
        await task_manager.broadcast(task_id, {
            "event": "progress", "phase": "generate",
            "progress": 60, "message": f"素材生成完成，共 {materials_count} 类"
        })

        # ── Step 3: 合成 (可选) ──
        template_path = config.get("template_path", "")
        border_path = config.get("border_path", "")

        if template_path and os.path.isfile(template_path):
            task_manager.update_task(task_id, phase="compose", progress=0.75,
                                     progress_message="正在合成最终视频...")
            await task_manager.broadcast(task_id, {
                "event": "phase", "phase": "compose",
                "progress": 75, "message": "正在合成最终视频..."
            })

            with open(template_path, "r", encoding="utf-8") as f:
                template = json.load(f)

            if not border_path:
                border_path = os.path.join(settings.borders_dir, "border_v3_frame120.png")

            output_path = os.path.join(
                settings.img_dir, "ad_output",
                f"pipeline_{task_id}.mp4"
            )
            result = run_compose(
                game_video_path=video_path,
                border_template_path=border_path,
                template=template,
                output_path=output_path,
            )

            if result:
                task_manager.update_task(task_id, status="completed", phase="done",
                                         progress=1.0, output_path=result,
                                         progress_message="制作完成！")
                await task_manager.broadcast(task_id, {
                    "event": "complete", "progress": 100,
                    "message": "制作完成！",
                    "output_path": result,
                    "download_url": f"/api/pipeline/{task_id}/download"
                })
            else:
                raise RuntimeError("合成失败，输出为空")
        else:
            # 只做了素材生成，没有模板合成
            task_manager.update_task(task_id, status="completed", phase="done",
                                     progress=1.0,
                                     progress_message=f"素材生成完成，共 {materials_count} 类")
            await task_manager.broadcast(task_id, {
                "event": "complete", "progress": 100,
                "message": f"素材生成完成，共 {materials_count} 类"
            })

    except Exception as e:
        error_msg = str(e)
        task_manager.update_task(task_id, status="failed",
                                 error_message=error_msg,
                                 progress_message=f"失败: {error_msg}")
        await task_manager.broadcast(task_id, {
            "event": "error",
            "message": error_msg,
            "traceback": traceback.format_exc(),
        })
