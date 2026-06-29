#!/usr/bin/env python3
"""Debug: 查看视频任务的实际返回"""
import os, requests, json, time

KEY = "sk-4ccb71fd7bb145fda45c0013c1f795f4"
H = {"Authorization": f"Bearer {KEY}"}
TASK_ID = "bf8ed46f-e622-42d5-9089-2c767ac3ac6f"  # 刚才完成的那个

r = requests.get(
    f"https://dashscope.aliyuncs.com/api/v1/tasks/{TASK_ID}",
    headers=H,
    timeout=30
)
print(json.dumps(r.json(), ensure_ascii=False, indent=2))
