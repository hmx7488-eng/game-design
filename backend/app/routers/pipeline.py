"""
全流程 API — POST /api/pipeline, GET /api/pipeline/:taskId
"""
import asyncio
import os
import json
import shutil
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse

from ..config import settings
from ..task_manager import task_manager
from ..services.pipeline_service import run_full_pipeline

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


@router.post("")
async def start_pipeline(
    game_video: UploadFile = File(...),
    ref_video: UploadFile = File(...),
    config: str = Form(default="{}"),
):
    """
    启动全流程：上传游戏视频 + 参考视频 → 分析 → 生成素材 → 合成。

    config JSON 可包含:
      - image_model (默认 qwen-image-2.0-pro)
      - image_size (默认 1024*1024)
      - animate (bool)
      - animate_model
      - template_path
      - border_path
    """
    parsed_config = json.loads(config) if isinstance(config, str) else config

    # 保存上传文件
    upload_dir = os.path.join(settings.img_dir, "raw")
    os.makedirs(upload_dir, exist_ok=True)

    game_path = os.path.join(upload_dir, game_video.filename or "game_video.mp4")
    ref_path = os.path.join(upload_dir, ref_video.filename or "ref_video.mp4")

    for file_obj, path in [(game_video, game_path), (ref_video, ref_path)]:
        content = await file_obj.read()
        with open(path, "wb") as f:
            f.write(content)

    # 创建任务
    task_id = task_manager.create_task(parsed_config)

    # 后台运行
    asyncio.create_task(
        run_full_pipeline(task_id, game_path, ref_path, parsed_config)
    )

    return {"task_id": task_id, "status": "started"}


@router.get("/{task_id}")
def get_pipeline_status(task_id: str):
    """查询任务状态（轮询兜底）"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.get("/{task_id}/download")
def download_output(task_id: str):
    """下载合成完成的视频文件"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    output_path = task.get("output_path", "")
    if not output_path or not os.path.isfile(output_path):
        raise HTTPException(status_code=404, detail="输出文件不存在或任务未完成")
    return FileResponse(
        output_path,
        media_type="video/mp4",
        filename=os.path.basename(output_path),
    )
