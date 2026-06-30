"""对已生成的 AI 边框用 qwen-vl-max 检测窗口位置并裁切"""
import sys, os
sys.path.insert(0, 'D:/project/demo/libtv-cli')
from ai_border_gen import detect_window_by_ai, apply_window, OUT_DIR

for v in ['v1', 'v2']:
    path = os.path.join(OUT_DIR, f'border_ai_{v}.png')
    print(f'=== {v} ===')
    coords = detect_window_by_ai(path)
    if coords:
        print(f'  AI 检测: {coords}')
        apply_window(path, *coords)
    else:
        print(f'  检测失败')
    print()
