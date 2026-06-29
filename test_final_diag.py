#!/usr/bin/env python3
"""最终诊断：小请求 OK，大请求超时 → 找出临界点 + 找到可用方案"""
import os, requests, json, base64

KEY = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
H = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
BASE = "https://dashscope.aliyuncs.com"
API = f"{BASE}/api/v1/services/aigc/multimodal-generation/generation"

# === Test 1: 正常图片分析（~2KB base64）===
print("=== Test 1: 正常图片 → qwen-vl ===")
# 生成一个 32x32 的简单 PNG
import struct, zlib
def make_png(w, h, r, g, b):
    def chunk(ctype, data):
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xffffffff)
    raw = b""
    for y in range(h):
        raw += b"\x00" + bytes([r, g, b]) * w
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")

png = make_png(32, 32, 255, 128, 0)
img_b64 = base64.b64encode(png).decode()
data_url = f"data:image/png;base64,{img_b64}"
print(f"图片: {len(png)}B, base64: {len(img_b64)}B")

body = {
    "model": "qwen-vl-max",
    "input": {"messages": [
        {"role": "user", "content": [
            {"image": data_url},
            {"text": "描述颜色。输出JSON:{\"desc\":\"\"}"}
        ]}
    ]},
    "parameters": {"temperature": 0.1, "max_tokens": 100}
}
r = requests.post(API, json=body, headers=H, timeout=30)
print(f"  Status: {r.status_code} {r.text[:200]}")

# === Test 2: 文件上传 purpose=file-extract ===
print("\n=== Test 2: 文件上传 (purpose=file-extract) ===")
VIDEO = os.path.join(os.path.dirname(__file__), "img", "Lark20260625-151859.mp4")
filesize = os.path.getsize(VIDEO)
print(f"视频: {filesize/1024:.0f}KB")

# 试试分块上传
print("尝试上传完整文件...")
with open(VIDEO, "rb") as f:
    r = requests.post(
        f"{BASE}/compatible-mode/v1/files",
        headers={"Authorization": f"Bearer {KEY}"},
        files={"file": ("video.mp4", f, "video/mp4")},
        data={"purpose": "file-extract"},
        timeout=120,
    )
print(f"  Status: {r.status_code}")
if r.status_code == 200:
    info = r.json()
    print(f"  file_id: {info.get('id', '?')}")

    # 用 file_id 做视频分析
    fid = info.get("id", "")
    print(f"\n=== Test 3: file_id → multimodal API ===")
    for ref_label, ref_val in [
        ("file_id直接", fid),
        ("oss路径", f"oss://dashscope/{fid}"),
    ]:
        print(f"  尝试 {ref_label}: {ref_val[:60]}")
        body = {
            "model": "qwen-vl-max",
            "input": {"messages": [
                {"role": "user", "content": [
                    {"video": ref_val},
                    {"text": "输出JSON:{\"materials\":[],\"overall_style\":\"\"}"}
                ]}
            ]},
            "parameters": {"temperature": 0.1, "max_tokens": 300}
        }
        try:
            r2 = requests.post(API, json=body, headers=H, timeout=60)
            print(f"    {r2.status_code}: {r2.text[:200]}")
            if r2.status_code == 200:
                print("    ✅ 成功了!")
                break
        except Exception as e:
            print(f"    ❌ {e}")
else:
    print(f"  错误: {r.text[:300]}")
    print(f"\n  可能原因: 2.5MB 超出当前网络环境的请求体限制")
    print(f"  需要换方案: 视频抽帧 → 图片分析 → 合并结果")
