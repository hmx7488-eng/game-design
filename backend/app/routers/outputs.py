"""
合成视频路由 — 列表 / 播放 / 下载
"""
import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..config import settings
from ..services.output_service import scan_output_videos, get_video_by_id

router = APIRouter(prefix="/api/outputs", tags=["outputs"])


@router.get("")
def list_outputs():
    """获取所有合成视频列表"""
    videos = scan_output_videos()
    return {
        "total": len(videos),
        "items": [
            {
                "id": v.id,
                "name": v.name,
                "size_mb": v.size_mb,
                "version": v.version,
                "created_at": v.created_at,
                "url": f"/api/outputs/{v.id}/play",
                "download_url": f"/api/outputs/{v.id}/download",
            }
            for v in videos
        ],
    }


@router.get("/{video_id}")
def get_output(video_id: int):
    v = get_video_by_id(video_id)
    if not v:
        raise HTTPException(status_code=404, detail="视频不存在")
    return {
        "id": v.id,
        "name": v.name,
        "size_mb": v.size_mb,
        "version": v.version,
        "created_at": v.created_at,
        "url": f"/api/outputs/{v.id}/play",
        "download_url": f"/api/outputs/{v.id}/download",
    }


@router.get("/{video_id}/play")
def play_output(video_id: int):
    """流式播放合成视频"""
    v = get_video_by_id(video_id)
    if not v or not os.path.isfile(v.path):
        raise HTTPException(status_code=404, detail="视频文件不存在")
    return FileResponse(v.path, media_type="video/mp4")


@router.get("/{video_id}/download")
def download_output(video_id: int):
    """下载合成视频"""
    v = get_video_by_id(video_id)
    if not v or not os.path.isfile(v.path):
        raise HTTPException(status_code=404, detail="视频文件不存在")
    return FileResponse(
        v.path,
        media_type="video/mp4",
        filename=v.name,
    )


@router.delete("/{video_id}")
def delete_output(video_id: int):
    v = get_video_by_id(video_id)
    if not v:
        raise HTTPException(status_code=404, detail="视频不存在")
    if os.path.isfile(v.path):
        os.remove(v.path)
    return {"status": "deleted", "id": video_id}
