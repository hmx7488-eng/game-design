#!/usr/bin/env python3
"""尝试所有可能的视频分析方式"""
import os, requests, json

KEY = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
VIDEO = os.path.join(os.path.dirname(__file__), "img", "Lark20260625-151859.mp4")
H = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
BASE = "https://dashscope.aliyuncs.com"
API = f"{BASE}/api/v1/services/aigc/multimodal-generation/generation"

# Step 1: 上传文件
print("上传视频...")
with open(VIDEO, "rb") as f:
    r = requests.post(f"{BASE}/compatible-mode/v1/files",
        headers={"Authorization": f"Bearer {KEY}"},
        files={"file": ("video.mp4", f, "video/mp4")},
        data={"purpose": "vision"}, timeout=60)
info = r.json()
print(f"file_id: {info.get('id','?')}")
fid = info.get("id", "")

# Step 2: 尝试各种引用格式
refs = [
    ("file_id", fid),
    ("oss_path", f"oss://dashscope/{fid}"),
    ("content_url", f"{BASE}/compatible-mode/v1/files/{fid}/content"),
]

for label, ref in refs:
    if not ref: continue
    print(f"\n尝试 [{label}]: {ref[:70]}...")
    body = {
        "model": "qwen-vl-max",
        "input": {"messages": [
            {"role": "user", "content": [
                {"video": ref},
                {"text": "这段视频有什么? JSON:{\"materials\":[],\"overall_style\":\"\"}"}
            ]}
        ]},
        "parameters": {"temperature": 0.1, "max_tokens": 300}
    }
    try:
        r = requests.post(API, json=body, headers=H, timeout=60)
        print(f"  {r.status_code}: {r.text[:200]}")
        if r.status_code == 200:
            print("  ✅ 成功!")
            break
    except Exception as e:
        print(f"  ❌ {e}")

# Step 3: 试试 chat completions 接口
print(f"\n--- 尝试 chat/completions ---")
body2 = {
    "model": "qwen-vl-max",
    "messages": [
        {"role": "user", "content": [
            {"type": "video_url", "video_url": {"url": fid}},
            {"type": "text", "text": "describe this video"}
        ]}
    ]
}
r = requests.post(f"{BASE}/compatible-mode/v1/chat/completions", json=body2, headers=H, timeout=60)
print(f"chat: {r.status_code}: {r.text[:300]}")
