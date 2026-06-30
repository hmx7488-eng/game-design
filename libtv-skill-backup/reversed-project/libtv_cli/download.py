"""
下载模块 — 从会话中提取并下载生成的图片/视频
"""

import json
import os
import re
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

from .client import query_session

# 匹配 libtv-res 资源 URL 的正则
_URL_PATTERN = re.compile(
    r'https://libtv-res\.liblib\.art/[^\s"\'<>]+\.(?:png|jpg|jpeg|webp|mp4|mov|webm)'
)


def extract_urls_from_messages(messages: list) -> list:
    """
    从会话消息中提取所有图片和视频结果 URL。

    支持两种来源:
    1. tool 角色消息中的 task_result.images/videos
    2. assistant 文本消息中的资源链接
    """
    urls = []

    for msg in messages:
        content = msg.get("content", "")
        if not content or not isinstance(content, str):
            continue

        # 从 task_result 中提取（toolmsg 返回的结果）
        if msg.get("role") == "tool":
            try:
                data = json.loads(content)
                task_result = data.get("task_result", {})
                for img in task_result.get("images", []):
                    preview = img.get("previewPath", "")
                    if preview:
                        urls.append(preview)
                for vid in task_result.get("videos", []):
                    preview = vid.get("previewPath", vid.get("url", ""))
                    if preview:
                        urls.append(preview)
            except (json.JSONDecodeError, AttributeError):
                pass

        # 从 assistant 文本消息中提取 URL
        if msg.get("role") == "assistant":
            found = _URL_PATTERN.findall(content)
            urls.extend(found)

    # 去重保序
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def _download_single(url: str, filepath: str) -> tuple:
    """下载单个文件，返回 (filepath, error_or_None)"""
    req = urllib.request.Request(url, headers={"User-Agent": "LibTV-CLI/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            with open(filepath, "wb") as f:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
        return filepath, None
    except Exception as e:
        return filepath, str(e)


def download_files(
    urls: list,
    output_dir: str = "",
    prefix: str = "",
    workers: int = 5,
) -> dict:
    """
    批量下载文件。

    参数:
        urls:       要下载的 URL 列表
        output_dir: 输出目录（默认 ~/Downloads/libtv_results/）
        prefix:     文件名前缀
        workers:    并行下载线程数

    返回:
        { output_dir, downloaded, total, errors? }
    """
    if not urls:
        return {"error": "未找到可下载的图片/视频 URL", "downloaded": [], "total": 0}

    output_dir = output_dir or os.path.expanduser("~/Downloads/libtv_results")
    os.makedirs(output_dir, exist_ok=True)

    # 构建下载任务
    tasks = []
    for i, url in enumerate(urls, 1):
        ext = os.path.splitext(url.split("?")[0])[-1] or ".png"
        if prefix:
            filename = f"{prefix}_{i:02d}{ext}"
        else:
            filename = f"{i:02d}{ext}"
        filepath = os.path.join(output_dir, filename)
        tasks.append((url, filepath))

    # 并行下载
    results = []
    errors = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_download_single, url, fp): (url, fp) for url, fp in tasks
        }
        for future in as_completed(futures):
            fp, err = future.result()
            if err:
                errors.append({"file": fp, "error": err})
            else:
                results.append(fp)

    results.sort()

    output = {
        "output_dir": output_dir,
        "downloaded": results,
        "total": len(results),
    }
    if errors:
        output["errors"] = errors
    return output


def download_from_session(
    session_id: str,
    output_dir: str = "",
    prefix: str = "",
    workers: int = 5,
) -> dict:
    """
    从会话中提取所有结果并下载。

    参数:
        session_id: 会话 ID
        output_dir: 输出目录
        prefix:     文件名前缀
        workers:    并行下载线程数

    返回:
        { output_dir, downloaded, total, errors? }
    """
    data = query_session(session_id)
    messages = data.get("messages", [])
    urls = extract_urls_from_messages(messages)
    return download_files(urls, output_dir=output_dir, prefix=prefix, workers=workers)
