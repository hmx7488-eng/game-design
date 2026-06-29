#!/usr/bin/env python3
"""v3 素材重新生成：使用优化后的 v6 prompt，配合 --animate 生成动画版"""
import os, sys

os.environ["DASHSCOPE_API_KEY"] = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
os.environ["DASHSCOPE_BASE_URL"] = "https://dashscope.aliyuncs.com"

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "libtv-cli"))

from libtv_cli.remix import remix

video_path = os.path.join(os.path.dirname(__file__), "img", "Lark20260625-151859.mp4")
output_dir = os.path.join(os.path.dirname(__file__), "img", "materials_output_v3")
analysis_json = os.path.join(os.path.dirname(__file__), "img", "materials_output", "_analysis.json")

print("=" * 60)
print("v3 素材重新生成 — v6 优化 Prompt + 动画化")
print(f"  分析结果: {analysis_json}")
print(f"  输出目录: {output_dir}")
print("=" * 60)

result = remix(
    video_path,
    output_dir=output_dir,
    skip_analysis=True,
    analysis_json=analysis_json,
    image_model="qwen-image-max",
    image_size="1024*1024",
    animate=True,
    animate_model="wan2.5-i2v-preview",
)

import json
print()
print("=" * 60)
print("生成完成:")
print(json.dumps(result, ensure_ascii=False, indent=2))
