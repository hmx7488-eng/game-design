"""
DashScope API 共享模块 — 鉴权、HTTP 封装

支持 OpenAI 兼容模式（生图 / 文件上传）和原生 DashScope API（生视频）。
"""

import os
import sys
import time

import requests

# ── 配置 ──────────────────────────────────────────────

_DEFAULT_BASE_URL = "https://dashscope-intl.aliyuncs.com"


def get_api_key() -> str:
    """读取 DASHSCOPE_API_KEY，未设置则报错退出"""
    key = os.environ.get("DASHSCOPE_API_KEY", "")
    if not key:
        print("错误：请设置 DASHSCOPE_API_KEY 环境变量", file=sys.stderr)
        sys.exit(1)
    return key


def get_base_url() -> str:
    """读取 DASHSCOPE_BASE_URL，默认国际站"""
    return os.environ.get("DASHSCOPE_BASE_URL", _DEFAULT_BASE_URL).rstrip("/")


def get_compat_base_url() -> str:
    """OpenAI 兼容模式 base URL"""
    return f"{get_base_url()}/compatible-mode/v1"


def _headers(extra: dict = None) -> dict:
    h = {
        "Authorization": f"Bearer {get_api_key()}",
        "Content-Type": "application/json",
    }
    if extra:
        h.update(extra)
    return h


# ── HTTP 封装 ─────────────────────────────────────────

def post(path: str, json_body: dict, extra_headers: dict = None, timeout: int = 300) -> dict:
    """POST 请求，自动拼接 base URL，带重试"""
    url = f"{get_base_url()}{path}"
    last_err = None
    for attempt in range(3):
        try:
            resp = requests.post(
                url,
                json=json_body,
                headers=_headers(extra_headers),
                timeout=timeout,
            )
            _raise_for_error(resp)
            return resp.json()
        except (requests.exceptions.ConnectionError,
                requests.exceptions.ReadTimeout,
                requests.exceptions.SSLError) as e:
            last_err = e
            if attempt < 2:
                delay = (attempt + 1) * 10
                print(f"  网络错误，{delay}s 后重试 ({attempt+2}/3)...",
                      file=sys.stderr)
                time.sleep(delay)
    print(f"网络错误: {last_err}", file=sys.stderr)
    sys.exit(1)


def get(path: str, extra_headers: dict = None) -> dict:
    """GET 请求，自动拼接 base URL"""
    url = f"{get_base_url()}{path}"
    resp = requests.get(url, headers=_headers(extra_headers), timeout=30)
    _raise_for_error(resp)
    return resp.json()


def post_multipart(path: str, files: dict, data: dict = None) -> dict:
    """multipart/form-data POST（用于文件上传）"""
    url = f"{get_compat_base_url()}{path}"
    resp = requests.post(
        url,
        files=files,
        data=data or {},
        headers={"Authorization": f"Bearer {get_api_key()}"},
        timeout=120,
    )
    _raise_for_error(resp)
    return resp.json()


def compat_post(path: str, json_body: dict) -> dict:
    """POST 到 OpenAI 兼容端点"""
    url = f"{get_compat_base_url()}{path}"
    resp = requests.post(
        url,
        json=json_body,
        headers={"Authorization": f"Bearer {get_api_key()}"},
        timeout=120,
    )
    _raise_for_error(resp)
    return resp.json()


def compat_get(path: str) -> dict:
    """GET 到 OpenAI 兼容端点"""
    url = f"{get_compat_base_url()}{path}"
    resp = requests.get(
        url,
        headers={"Authorization": f"Bearer {get_api_key()}"},
        timeout=30,
    )
    _raise_for_error(resp)
    return resp.json()


# ── 错误处理 ──────────────────────────────────────────

def _raise_for_error(resp: requests.Response):
    if resp.ok:
        return
    try:
        body = resp.text[:500]
    except Exception:
        body = "(无法读取响应体)"
    print(f"API 错误 {resp.status_code}: {body}", file=sys.stderr)
    sys.exit(1)
