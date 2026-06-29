#!/usr/bin/env python3
"""恢复：检查上次中断的任务 + 断点继续动画化"""
import os, sys, json, requests

KEY = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
H = {"Authorization": f"Bearer {KEY}"}

# 查上次那个中断的任务
task_id = "549c0ad8-46fe-4404-9cf1-1327530fc497"
r = requests.get(f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}", headers=H, timeout=15)
data = r.json()
status = data.get("output", {}).get("task_status", "?")
video_url = data.get("output", {}).get("video_url", "")
print(f"任务 {task_id[:20]}... 状态: {status}")
if video_url:
    print(f"视频: {video_url[:80]}...")
    # 下载
    output_dir = os.path.join(os.path.dirname(__file__), "img", "materials_output", "text_animations", "胜利金额提示", "animated")
    os.makedirs(output_dir, exist_ok=True)
    os.system(f'curl -L -o "{output_dir}/胜利金额提示_01_v0.mp4" "{video_url}" 2>&1 | tail -2')
    print("已下载!")
elif status in ("PENDING", "RUNNING"):
    print("任务仍在运行，稍后重试")
else:
    print(f"完整响应: {json.dumps(data, ensure_ascii=False, indent=2)[:500]}")
