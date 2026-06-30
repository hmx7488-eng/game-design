"""
系统诊断：对比三种 game_window 检测方法 + compose 实际效果预测
用法: python detect_window.py [rgba文件路径]
"""
import cv2, json, numpy as np, sys, os

path = sys.argv[1] if len(sys.argv) > 1 else 'D:/project/demo/img/borders/ai/border_ai_05_rgba.png'
rgba = cv2.imread(path, cv2.IMREAD_UNCHANGED)
if rgba is None or rgba.shape[2] < 4:
    print(f'不是 RGBA: {path}')
    sys.exit(1)

alpha = rgba[:, :, 3]
h, w = alpha.shape[:2]
print(f'文件: {os.path.basename(path)}')
print(f'尺寸: {w}×{h}')

# ── alpha 分布 ──
a0 = (alpha == 0).sum()
a255 = (alpha == 255).sum()
amid = alpha.size - a0 - a255
print(f'\n=== Alpha 分布 ===')
print(f'alpha=0 (透明):    {a0:>8} ({a0/alpha.size*100:5.1f}%)')
print(f'alpha=255 (不透明): {a255:>8} ({a255/alpha.size*100:5.1f}%)')
print(f'半透明 (1~254):     {amid:>8} ({amid/alpha.size*100:5.1f}%)')

# ── alpha 逐行/列均值（最顶部和最底部 5 行） ──
row_mean = alpha.mean(axis=1)
col_mean = alpha.mean(axis=0)
print(f'\n=== 逐行 alpha 均值（顶部 10 行 + 底部 10 行）===')
for i in list(range(10)) + list(range(h-10, h)):
    bar = '#' * int(row_mean[i] / 255 * 40)
    print(f'  行{i:4d}: mean={row_mean[i]:6.1f} |{bar}')

print(f'\n=== 逐列 alpha 均值（最左 10 列 + 最右 10 列）===')
for i in list(range(10)) + list(range(w-10, w)):
    bar = '#' * int(col_mean[i] / 255 * 40)
    print(f'  列{i:4d}: mean={col_mean[i]:6.1f} |{bar}')

# ── 方法 1: row_mean 法（compose 默认） ──
old_rows = np.where(row_mean < 128)[0]
old_cols = np.where(col_mean < 128)[0]
print(f'\n=== 方法1: row_mean (compose 默认, threshold=128) ===')
if len(old_rows) > 0 and len(old_cols) > 0:
    r1 = {"x": int(old_cols[0]), "y": int(old_rows[0]),
          "w": int(old_cols[-1] - old_cols[0] + 1),
          "h": int(old_rows[-1] - old_rows[0] + 1)}
    print(f'  窗口: x={r1["x"]} y={r1["y"]} w={r1["w"]} h={r1["h"]}')
    print(f'  占画布: {r1["w"]/w*100:.0f}% × {r1["h"]/h*100:.0f}%')
else:
    r1 = None
    print(f'  未检测到窗口')

# ── 方法 2: "any" 法（新方案，列/行有任一透明像素即算） ──
transparent = alpha < 128
t_rows = np.any(transparent, axis=1)
t_cols = np.any(transparent, axis=0)
print(f'\n=== 方法2: "any"法 (列/行只要有1个透明像素就属于窗口) ===')
if t_rows.any() and t_cols.any():
    y0, y1 = int(np.where(t_rows)[0][0]), int(np.where(t_rows)[0][-1] + 1)
    x0, x1 = int(np.where(t_cols)[0][0]), int(np.where(t_cols)[0][-1] + 1)
    r2 = {"x": x0, "y": y0, "w": x1-x0, "h": y1-y0}
    print(f'  窗口: x={r2["x"]} y={r2["y"]} w={r2["w"]} h={r2["h"]}')
    print(f'  占画布: {r2["w"]/w*100:.0f}% × {r2["h"]/h*100:.0f}%')
else:
    r2 = None
    print(f'  未检测到窗口')

# ── 方法 3: 全画布（border_ai_04 的实际行为） ──
r3 = {"x": 0, "y": 0, "w": w, "h": h}
print(f'\n=== 方法3: 全画布 (border_ai_04 模式) ===')
print(f'  窗口: x=0 y=0 w={w} h={h} (100% × 100%)')

# ── 关键诊断 ──
print(f'\n{"="*60}')
print(f'诊断结论:')
print(f'{"="*60}')

# 哪些行完全没有透明像素（边框"硬边缘"）？
fully_opaque_rows = np.where(~t_rows)[0]
print(f'完全无透明像素的行: {len(fully_opaque_rows)}/{h} 行')

# 哪些列完全没有透明像素？
fully_opaque_cols = np.where(~t_cols)[0]
print(f'完全无透明像素的列: {len(fully_opaque_cols)}/{w} 列')

if r1 and r2:
    print(f'\n方法1 vs 方法2 差异:')
    print(f'  row_mean 比 any法 窄 {r2["w"]-r1["w"]}px, 矮 {r2["h"]-r1["h"]}px')
    print(f'  原因: 装饰元素伸入窗口 → 所在行 row_mean 被推高 → 整行排除')

if len(fully_opaque_rows) > 0:
    print(f'\n顶部不透明白边: {fully_opaque_rows[0]}px')
    print(f'底部不透明白边: {h - fully_opaque_rows[-1] - 1}px')
    print(f'→ 全画布模式下游戏视频会在这 {fully_opaque_rows[0] + h - fully_opaque_rows[-1] - 1} 行露出')

# 保存方法2结果
json_path = path.replace('.png', '_window.json').replace('_rgba_window', '_window')
if r2:
    with open(json_path, 'w') as jf:
        json.dump(r2, jf)
    print(f'\n已保存 (方法2): {json_path}')
