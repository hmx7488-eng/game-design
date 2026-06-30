"""
全流程编排服务 — remix → compose，支持取消
"""
import asyncio
import json
import os
import sys
import traceback

LIBTV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "libtv-cli")
if LIBTV_PATH not in sys.path:
    sys.path.insert(0, LIBTV_PATH)


class PipelineError(Exception):
    """libtv_cli 内部错误（替代 sys.exit）"""


def _wrap_sys_exit(func):
    """包装器：拦截 libtv_cli 内部的 sys.exit() 调用"""
    import functools
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        original_exit = sys.exit
        def _fake_exit(code=0):
            raise PipelineError(f"libtv_cli 内部错误 (exit code={code})")
        sys.exit = _fake_exit
        try:
            return func(*args, **kwargs)
        finally:
            sys.exit = original_exit
    return wrapper


# 包装 libtv_cli 函数，防止 sys.exit() 杀死整个服务器
from libtv_cli.vision import analyze_video as _analyze_video
from libtv_cli.remix import remix as _remix

_analyze_video = _wrap_sys_exit(_analyze_video)
_remix = _wrap_sys_exit(_remix)

from ..config import settings
from ..task_manager import task_manager
from ..services.compose_service import run_compose


async def _check_cancelled(task_id: str):
    """检查任务是否已被取消，若是则抛出 CancelledError"""
    if task_manager.is_cancelled(task_id):
        raise asyncio.CancelledError(f"任务 {task_id} 已被取消")


async def run_full_pipeline(task_id: str, video_path: str, ref_video_path: str,
                             config: dict):
    """执行完整的 remix → compose 流程，每步间检查取消状态"""

    try:
        task_manager.update_task(task_id, status="running", phase="analyze",
                                 progress=0.05, progress_message="正在分析参考视频...")
        await task_manager.broadcast(task_id, {
            "event": "phase", "phase": "analyze",
            "progress": 5, "message": "正在分析参考视频..."
        })

        # ── Step 1: 分析参考视频 ──
        await _check_cancelled(task_id)
        analysis = _analyze_video(
            ref_video_path,
            model=config.get("vision_model", "qwen-vl-max"),
        )

        await _check_cancelled(task_id)
        await task_manager.broadcast(task_id, {
            "event": "phase", "phase": "generate",
            "progress": 20, "message": f"识别到 {len(analysis.get('materials', []))} 类素材，开始生成..."
        })

        # ── Step 2: 生成素材 ──
        task_manager.update_task(task_id, phase="generate", progress=0.2,
                                 progress_message="正在生成AI素材...")

        output_dir = os.path.join(settings.img_dir, "materials_output_v3")
        remix_result = _remix(
            video_path=video_path,
            output_dir=output_dir,
            vision_model=config.get("vision_model", "qwen-vl-max"),
            image_model=config.get("image_model", "qwen-image-2.0-pro"),
            image_size=config.get("image_size", "1024*1024"),
            animate=config.get("animate", False),
            animate_model=config.get("animate_model", "wan2.5-i2v-preview"),
        )

        await _check_cancelled(task_id)
        materials_count = remix_result.get("materials_count", 0)
        await task_manager.broadcast(task_id, {
            "event": "progress", "phase": "generate",
            "progress": 60, "message": f"素材生成完成，共 {materials_count} 类"
        })

        # ── Step 3: 合成 (可选) ──
        template_path = config.get("template_path", "")
        border_path = config.get("border_path", "")

        if template_path and os.path.isfile(template_path):
            await _check_cancelled(task_id)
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

            await _check_cancelled(task_id)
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
            task_manager.update_task(task_id, status="completed", phase="done",
                                     progress=1.0,
                                     progress_message=f"素材生成完成，共 {materials_count} 类")
            await task_manager.broadcast(task_id, {
                "event": "complete", "progress": 100,
                "message": f"素材生成完成，共 {materials_count} 类"
            })

    except asyncio.CancelledError:
        task_manager.update_task(task_id, status="cancelled",
                                 progress_message="任务已被用户取消")
        await task_manager.broadcast(task_id, {
            "event": "cancelled",
            "message": "任务已被用户取消"
        })

    except (PipelineError, Exception) as e:
        error_msg = str(e)
        task_manager.update_task(task_id, status="failed",
                                 error_message=error_msg,
                                 progress_message=f"失败: {error_msg}")
        await task_manager.broadcast(task_id, {
            "event": "error",
            "message": error_msg,
            "traceback": traceback.format_exc(),
        })

    finally:
        task_manager.cleanup_task(task_id)
