"""
合成视频产出服务 — 扫描 ad_output 目录
"""
import os
import time
from dataclasses import dataclass

from ..config import settings


@dataclass
class OutputVideo:
    id: int
    name: str
    path: str
    size_mb: float
    version: str
    created_at: str


def scan_output_videos() -> list[OutputVideo]:
    """扫描所有 ad_output* 目录，返回合成视频列表"""
    videos = []
    vid_id = 0
    img_dir = settings.img_dir

    for entry in sorted(os.listdir(img_dir)):
        if not entry.startswith("ad_output"):
            continue
        dir_path = os.path.join(img_dir, entry)
        if not os.path.isdir(dir_path):
            continue

        version = entry.replace("ad_output", "").lstrip("_v") or "1"

        for f in sorted(os.listdir(dir_path)):
            if not f.endswith(".mp4"):
                continue
            fp = os.path.join(dir_path, f)
            stat = os.stat(fp)
            vid_id += 1
            videos.append(OutputVideo(
                id=vid_id,
                name=f,
                path=fp,
                size_mb=round(stat.st_size / (1024 * 1024), 1),
                version=f"v{version}",
                created_at=time.strftime(
                    "%Y-%m-%d %H:%M",
                    time.localtime(stat.st_mtime)
                ),
            ))

    return sorted(videos, key=lambda v: v.created_at, reverse=True)


def get_video_by_id(video_id: int) -> OutputVideo | None:
    for v in scan_output_videos():
        if v.id == video_id:
            return v
    return None
