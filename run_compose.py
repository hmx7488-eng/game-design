import json, os
from libtv_cli.compose import compose

with open('D:/project/demo/img/ad_template_v7.json', encoding='utf-8') as f:
    template = json.load(f)

# === 选择边框文件 ===
border_rgba = 'D:/project/demo/img/borders/ai/border_ai_v4_rgba.png'
out_path = 'D:/project/demo/img/test_ai_border_v4.mp4'

if not os.path.exists(border_rgba):
    print(f'错误：边框文件不存在: {border_rgba}')
    exit(1)

# === game_window: 固定 85% 居中窗口，保持画布 9:16 比例 ===
# 不依赖 alpha 检测——边框 alpha 通道边缘不规则时检测不可靠
CANVAS_W, CANVAS_H = 720, 1280
WIN_W_RATIO = 0.85
win_w = int(CANVAS_W * WIN_W_RATIO)
win_h = int(win_w * CANVAS_H / CANVAS_W)  # 保持 9:16 画布比例 (612×1088)
win_x = (CANVAS_W - win_w) // 2
win_y = (CANVAS_H - win_h) // 2

template['game_window'] = {"x": win_x, "y": win_y, "width": win_w, "height": win_h}

print(f'边框: {border_rgba}')
print(f'game_window: {WIN_W_RATIO*100:.0f}% 9:16 ({win_x}, {win_y}, {win_w}×{win_h})')
print(f'输出: {out_path}')

compose(
    'D:/project/demo/img/ex02.mp4',
    border_rgba,
    template,
    'D:/project/demo/img/materials_output_v3',
    out_path,
    seed=42
)
