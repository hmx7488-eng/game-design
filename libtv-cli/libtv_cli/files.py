"""
文件上传模块 — 上传图片/视频到 DashScope（OpenAI 兼容 /v1/files）

DashScope 支持以下 purpose：
- "vision" — 上传参考图片用于生图/图编辑
"""

import mimetypes
import os
import sys

from .api import post_multipart

ALLOWED_PREFIXES = ("image/", "video/")
MAX_FILE_SIZE = 200 * 1024 * 1024  # 200MB


def upload_file(file_path: str, purpose: str = "vision") -> dict:
    """
    上传本地文件到 DashScope。

    参数:
        file_path: 本地文件路径
        purpose:   上传用途（默认 "vision"）

    返回:
        { id, filename, bytes, created_at, object }
    """
    if not os.path.isfile(file_path):
        print(f"错误：文件不存在: {file_path}", file=sys.stderr)
        sys.exit(1)

    # 文件大小检查
    file_size = os.path.getsize(file_path)
    if file_size > MAX_FILE_SIZE:
        print(
            f"错误：文件过大 ({file_size / 1024 / 1024:.1f}MB)，"
            f"限制 {MAX_FILE_SIZE / 1024 / 1024:.0f}MB",
            file=sys.stderr,
        )
        sys.exit(1)

    # 检查 MIME 类型
    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type and not any(mime_type.startswith(p) for p in ALLOWED_PREFIXES):
        print(
            f"错误：不支持的文件类型: {mime_type}，仅支持图片和视频",
            file=sys.stderr,
        )
        sys.exit(1)

    filename = os.path.basename(file_path)
    with open(file_path, "rb") as f:
        resp = post_multipart(
            "/files",
            files={"file": (filename, f, mime_type or "application/octet-stream")},
            data={"purpose": purpose},
        )

    return resp
