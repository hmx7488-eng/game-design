#!/usr/bin/env python3
"""测试视频分析（抽帧模式）"""
import os, sys, json

os.environ["DASHSCOPE_API_KEY"] = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
os.environ["DASHSCOPE_BASE_URL"] = "https://dashscope.aliyuncs.com"

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "libtv-cli"))

from libtv_cli.vision import analyze_video

video_path = os.path.join(os.path.dirname(__file__), "img", "Lark20260625-151859.mp4")

print("正在分析视频（抽帧模式）...")
print("=" * 50)

result = analyze_video(video_path)

print()
print("=" * 50)
print("分析结果:")
print(json.dumps(result, ensure_ascii=False, indent=2))
