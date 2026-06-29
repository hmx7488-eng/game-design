#!/usr/bin/env python3
"""诊断网络问题 + 尝试小文件"""
import os, requests, json, base64, struct, io

KEY = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
H = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
BASE = "https://dashscope.aliyuncs.com"
API = f"{BASE}/api/v1/services/aigc/multimodal-generation/generation"

# 创建一个小测试视频（1帧，~50KB）
print("=== 创建50KB测试视频 ===")
# 最简单的: 用 1 张极小图片模拟
img_data = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
    "+P+/HgAFhAJ/atwC1QAAAABJRU5ErkJggg=="
)
img_b64 = base64.b64encode(img_data).decode()
data_url = f"data:image/png;base64,{img_b64}"
print(f"图片大小: {len(img_data)} bytes, base64: {len(img_b64)} bytes")

# 测试: 小图片请求
print("\n=== 测试小图片请求 ===")
body = {
    "model": "qwen-vl-max",
    "input": {"messages": [
        {"role": "user", "content": [
            {"image": data_url},
            {"text": "描述这张图。输出JSON:{\"desc\":\"\"}"}
        ]}
    ]},
    "parameters": {"temperature": 0.1, "max_tokens": 100}
}
try:
    r = requests.post(API, json=body, headers=H, timeout=30)
    print(f"Status: {r.status_code}, Body: {r.text[:200]}")
except Exception as e:
    print(f"失败: {e}")

# 创建小视频: ~100KB
print("\n=== 创建100KB测试视频 ===")
# 生成 100KB 随机数据作为假视频
fake_video = os.path.join(os.path.dirname(__file__), "img", "_test_small.mp4")
with open(fake_video, "wb") as f:
    # 写入最小的 MP4 头
    f.write(b"\x00\x00\x00\x1c\x66\x74\x79\x70\x6d\x70\x34\x32")
    f.write(os.urandom(100 * 1024))
print(f"假视频: {os.path.getsize(fake_video)/1024:.0f}KB")

# 用 multipart 上传
print("\n=== 测试 100KB 文件上传 ===")
with open(fake_video, "rb") as f:
    r = requests.post(
        f"{BASE}/compatible-mode/v1/files",
        headers={"Authorization": f"Bearer {KEY}"},
        files={"file": ("test.mp4", f, "video/mp4")},
        data={"purpose": "vision"},
        timeout=60,
    )
print(f"Upload: {r.status_code}")
if r.status_code == 200:
    info = r.json()
    print(f"file_id: {info.get('id', '?')}")
    fid = info.get("id", "")

    # 用 file_id 做分析
    print("\n=== 用 file_id 做视频分析 ===")
    body2 = {
        "model": "qwen-vl-max",
        "input": {"messages": [
            {"role": "user", "content": [
                {"video": fid},
                {"text": "JSON:{\"materials\":[],\"overall_style\":\"\"}"}
            ]}
        ]},
        "parameters": {"temperature": 0.1, "max_tokens": 100}
    }
    r2 = requests.post(API, json=body2, headers=H, timeout=60)
    print(f"Analysis: {r2.status_code}: {r2.text[:300]}")
else:
    print(f"错误: {r.text[:200]}")
    print("\n>>> 网络环境对大请求体有限制。需要换方案。")
