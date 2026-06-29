#!/usr/bin/env python3
"""批量动画化所有素材，每种注入不同变化"""
import os, sys, json

os.environ["DASHSCOPE_API_KEY"] = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
os.environ["DASHSCOPE_BASE_URL"] = "https://dashscope.aliyuncs.com"

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "libtv-cli"))

from libtv_cli.animate import animate_material_batch, _random_variation

output_dir = os.path.join(os.path.dirname(__file__), "img", "materials_output")
analysis_path = os.path.join(output_dir, "_analysis.json")

with open(analysis_path, "r", encoding="utf-8") as f:
    analysis = json.load(f)

total_done = 0
for m in analysis["materials"]:
    mat_type = m["type"]
    mat_name = m["name"]
    anim_desc = m.get("animation", "")
    if not anim_desc:
        continue

    safe = "".join(c if c.isalnum() or c in "._ " else "_" for c in mat_name).strip().replace(" ", "_").lower()
    folder = os.path.join(output_dir, f"{mat_type}s", safe)

    pngs = sorted([os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".png")])
    if not pngs:
        continue

    # 跳过已动画化的
    anim_dir = os.path.join(folder, "animated")
    existing = set()
    if os.path.isdir(anim_dir):
        existing = set(os.listdir(anim_dir))
    todo = [p for p in pngs if not any(os.path.basename(p).replace(".png","") in e for e in existing)]
    if not todo:
        print(f"跳过 [{mat_type}] {mat_name} (已完成)")
        continue

    print(f"\n{'='*50}")
    print(f"动画化: [{mat_type}] {mat_name} × {len(todo)}")
    print(f"  基础描述: {anim_desc}")
    for i in range(min(3, len(todo))):
        print(f"  变体{i}: {_random_variation(i)}")

    results = animate_material_batch(todo, animation_desc=anim_desc, output_dir=anim_dir)
    ok = sum(1 for r in results if r["status"] == "SUCCEEDED")
    total_done += ok
    print(f"  → {ok}/{len(todo)} 成功")

print(f"\n总计: {total_done} 个动画生成完成")
