"""
合成 API — 单次合成 + 预览帧 + 批量
"""
import base64
import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..config import settings
from ..services.compose_service import run_compose, run_batch_compose, preview_frame

router = APIRouter(prefix="/api/compose", tags=["compose"])


class ComposeRequest(BaseModel):
    game_video_path: str
    border_template_path: str
    template: dict
    seed: int | None = None


class BatchComposeRequest(BaseModel):
    game_video_path: str
    border_template_path: str
    template: dict
    count: int = 5


class PreviewFrameRequest(BaseModel):
    template: dict
    frame_idx: int = 0


@router.post("")
def single_compose(req: ComposeRequest):
    result = run_compose(
        game_video_path=req.game_video_path,
        border_template_path=req.border_template_path,
        template=req.template,
        seed=req.seed,
    )
    if not result:
        raise HTTPException(status_code=500, detail="合成失败")
    return {"output_path": result, "status": "completed"}


@router.post("/preview-frame")
def get_preview_frame(req: PreviewFrameRequest):
    """返回合成预览帧的 base64 JPEG"""
    jpeg_bytes = preview_frame(req.template, req.frame_idx)
    b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
    return {"preview": f"data:image/jpeg;base64,{b64}"}


@router.post("/batch")
def batch_compose(req: BatchComposeRequest):
    results = run_batch_compose(
        game_video_path=req.game_video_path,
        border_template_path=req.border_template_path,
        template=req.template,
        count=req.count,
    )
    return {"variants": len(results), "outputs": results}
