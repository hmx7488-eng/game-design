"""分析参考广告视频的边框结构"""
import cv2
import numpy as np

ref = cv2.VideoCapture(r'D:\project\demo\img\Lark20260625-151859.mp4')
ref.set(cv2.CAP_PROP_POS_FRAMES, 247)
ok, frame = ref.read()
ref.release()

h, w = frame.shape[:2]
r = frame[..., 2].astype(float)
g = frame[..., 1].astype(float)
B = frame[..., 0].astype(float)

print('=== 行方向 (上→下) ===')
for y in range(0, h, 40):
    seg_r = r[y:y+1, :].mean()
    seg_g = g[y:y+1, :].mean()
    seg_b = B[y:y+1, :].mean()
    ratio = seg_r / (seg_g + seg_b + 1)
    print(f'y={y:4d}: R={seg_r:.0f} G={seg_g:.0f} B={seg_b:.0f} ratio={ratio:.3f}')

print('\n=== 列方向 (左→右) ===')
col_r = r.mean(axis=0)
col_g = g.mean(axis=0)
col_b = B.mean(axis=0)
col_ratio = col_r / (col_g + col_b + 1)
for x in range(0, w, 40):
    print(f'x={x:4d}: R={col_r[x]:.0f} G={col_g[x]:.0f} B={col_b[x]:.0f} ratio={col_ratio[x]:.3f}')

print('\n=== 关键区域 ===')
center = frame[h//2-50:h//2+50, w//2-50:w//2+50]
cb, cg, cr = center[...,0].mean(), center[...,1].mean(), center[...,2].mean()
print(f'中心 50x50: BGR=({cb:.0f},{cg:.0f},{cr:.0f})')

top = frame[0:50, :]
tb, tg, tr = top[...,0].mean(), top[...,1].mean(), top[...,2].mean()
print(f'上边 50px: BGR=({tb:.0f},{tg:.0f},{tr:.0f})')
