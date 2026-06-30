"""
下载模块 — 批量下载图片/视频文件

从 URL 列表并行下载，支持自定义输出目录和文件名前缀。
"""

import os
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed


def _download_single(url: str, filepath: str) -> tuple:
    """下载单个文件，返回 (filepath, error_or_None)"""
    req = urllib.request.Request(url, headers={"User-Agent": "LibTV-CLI/2.0"})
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
        return {"error": "未提供下载 URL", "downloaded": [], "total": 0}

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
