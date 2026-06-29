#!/usr/bin/env python3
"""测试批量合成：原始游戏视频 + 随机素材 → 5 个广告变体"""
import os, sys, json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "libtv-cli"))
from libtv_cli.compose import batch_compose

base = os.path.dirname(__file__)
background = os.path.join(base, "img", "raw01.MP4")
template_path = os.path.join(base, "img", "ad_template.json")
materials = os.path.join(base, "img", "materials_output")
output_dir = os.path.join(base, "img", "ad_output")

with open(template_path, "r", encoding="utf-8") as f:
    template = json.load(f)

print(f"背景: {background}")
print(f"模板: {len(template['slots'])} 个 slot")
print(f"素材库: {materials}")
print(f"输出: {output_dir}")
print(f"{'='*50}")

results = batch_compose(
    background_path=background,
    template=template,
    materials_dir=materials,
    output_dir=output_dir,
    count=5,
)

print(f"\n{'='*50}")
print(f"完成: {len(results)} 个变体")
for r in results:
    size_mb = os.path.getsize(r) / 1024 / 1024
    print(f"  {os.path.basename(r)} ({size_mb:.1f}MB)")
