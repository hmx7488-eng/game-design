#!/usr/bin/env python3
"""测试文件上传方式获取视频 URL，然后用 URL 做视频分析"""
import os, sys, requests, json, base64

KEY = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
VIDEO = os.path.join(os.path.dirname(__file__), "img", "Lark20260625-151859.mp4")
HEADERS = {"Authorization": f"Bearer {KEY}"}
BASE = "https://dashscope.aliyuncs.com"

print(f"视频文件: {VIDEO} ({os.path.getsize(VIDEO)/1024:.0f}KB)")

# ── 方案1: base64 + 长超时 ──
print("\n=== 方案1: base64 编码 + 300s 超时 ===")
with open(VIDEO, "rb") as f:
    video_bytes = f.read()
video_b64 = base64.b64encode(video_bytes).decode()
data_url = f"data:video/mp4;base64,{video_b64}"
print(f"base64 大小: {len(video_b64)/1024:.0f}KB")

body = {
    "model": "qwen-vl-max",
    "input": {
        "messages": [
            {"role": "system", "content": [{"text": "你是一个视频素材分析专家。"}]},
            {"role": "user", "content": [
                {"video": data_url},
                {"text": "请分析视频中有什么素材元素。输出JSON: {\"materials\":[],\"overall_style\":\"\"}"}
            ]}
        ]
    },
    "parameters": {"temperature": 0.1, "max_tokens": 2000}
}

print("发送请求 (timeout=300s)...")
try:
    r = requests.post(
        f"{BASE}/api/v1/services/aigc/multimodal-generation/generation",
        json=body,
        headers={**HEADERS, "Content-Type": "application/json"},
        timeout=300
    )
    print(f"Status: {r.status_code}")
    print(f"Response: {r.text[:1000]}")
except Exception as e:
    print(f"失败: {e}")
