#!/usr/bin/env python3
"""完整流程：视频分析 → 素材二创 → 入库"""
import os, sys

os.environ["DASHSCOPE_API_KEY"] = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
os.environ["DASHSCOPE_BASE_URL"] = "https://dashscope.aliyuncs.com"

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "libtv-cli"))

from libtv_cli.remix import remix

video_path = os.path.join(os.path.dirname(__file__), "img", "Lark20260625-151859.mp4")
output_dir = os.path.join(os.path.dirname(__file__), "img", "materials_output")

# 跳过分析（已有结果），直接用之前保存的分析 JSON 做生成
# 如果没有 _analysis.json 就先跑一次完整 remix
analysis_json = os.path.join(output_dir, "_analysis.json")

if os.path.exists(analysis_json):
    print("发现已有分析结果，跳过分析直接生成素材...")
    result = remix(
        video_path,
        output_dir=output_dir,
        skip_analysis=True,
        analysis_json=analysis_json,
        image_model="qwen-image-max",
        image_size="1024*1024",
    )
else:
    print("首次运行，先分析视频...")
    result = remix(
        video_path,
        output_dir=output_dir,
        image_model="qwen-image-max",
        image_size="1024*1024",
    )

import json
print()
print("=" * 60)
print("素材库结构:")
print(json.dumps(result, ensure_ascii=False, indent=2))
