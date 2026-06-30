"""
合成服务 — 封装 libtv_cli.compose（防 sys.exit 保护）
"""
import functools
import os
import sys

LIBTV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "libtv-cli")
if LIBTV_PATH not in sys.path:
    sys.path.insert(0, LIBTV_PATH)


class ComposeError(Exception):
    """libtv_cli 内部错误"""


def _wrap_sys_exit(func):
    """拦截 libtv_cli 内部的 sys.exit() 调用"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        original_exit = sys.exit
        def _fake_exit(code=0):
            raise ComposeError(f"libtv_cli compose 错误 (exit code={code})")
        sys.exit = _fake_exit
        try:
            return func(*args, **kwargs)
        finally:
            sys.exit = original_exit
    return wrapper


from libtv_cli.compose import compose as _compose, batch_compose as _batch_compose

compose = _wrap_sys_exit(_compose)
batch_compose = _wrap_sys_exit(_batch_compose)

from ..config import settings


def run_compose(
    game_video_path: str,
    border_template_path: str,
    template: dict,
    output_path: str = "",
    seed: int = None,
) -> str:
    """
    执行单次合成。

    参数:
        game_video_path:     游戏视频文件路径
        border_template_path: 边框 RGBA PNG 路径
        template:            合成模板 dict（slots + game_window + duration 等）
        output_path:          输出 MP4 路径（默认自动生成）
        seed:                 随机种子（None = 随机）

    返回:
        输出文件路径，失败返回空字符串
    """
    if not output_path:
        import uuid
        output_path = os.path.join(
            settings.img_dir, "ad_output",
            f"compose_{uuid.uuid4().hex[:8]}.mp4"
        )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    result = compose(
        game_video_path=game_video_path,
        border_template_path=border_template_path,
        template=template,
        materials_dir=settings.materials_dirs[-1],
        output_path=output_path,
        seed=seed,
    )
    return result


def run_batch_compose(
    game_video_path: str,
    border_template_path: str,
    template: dict,
    count: int = 5,
    output_dir: str = "",
) -> list:
    """批量合成多条广告变体"""
    if not output_dir:
        import uuid
        output_dir = os.path.join(
            settings.img_dir, "ad_output",
            f"batch_{uuid.uuid4().hex[:8]}"
        )
    os.makedirs(output_dir, exist_ok=True)

    return batch_compose(
        game_video_path=game_video_path,
        border_template_path=border_template_path,
        template=template,
        materials_dir=settings.materials_dirs[-1],
        output_dir=output_dir,
        count=count,
    )


def preview_frame(template: dict, frame_idx: int = 0) -> bytes:
    """
    生成单帧预览 — 调用 compose 生成 1 帧，返回 JPEG bytes。
    注意：compose 至少需要 1 帧素材视频，此处简化：返回占位帧。
    完整实现需调用实际 compose 并截取。
    """
    # 占位：返回一个简单的黑色画布 JPEG
    import cv2
    import numpy as np
    cw = template.get("canvas", {}).get("width", 720)
    ch = template.get("canvas", {}).get("height", 1280)
    canvas = np.zeros((ch, cw, 3), dtype=np.uint8)
    canvas[:] = (9, 9, 11)  # zinc-950
    _, jpeg = cv2.imencode(".jpg", canvas, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return jpeg.tobytes()
