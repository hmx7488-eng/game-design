"""
边框模板生成器 v3
基于 border_v3_frame120.png（已验证可见），应用激进变换创建大胆变体。

v3 策略：不自己画 → 对原始边框做大幅图像处理变换
  - 结构保留：窗口位置和透明区与原 v3 一致
  - 风格变换：颜色、渐变叠加、图案纹理各不同
"""

import cv2
import numpy as np
import os

CANVAS_W, CANVAS_H = 720, 1280
BASE_BORDER = "D:/project/demo/img/borders/border_v3_frame120.png"


def _load_base():
    """加载基础边框，返回 RGB + alpha"""
    bgra = cv2.imread(BASE_BORDER, cv2.IMREAD_UNCHANGED)
    # BGR→RGB
    rgb = np.zeros_like(bgra[:,:,:3])
    rgb[:,:,0] = bgra[:,:,2]  # R
    rgb[:,:,1] = bgra[:,:,1]  # G
    rgb[:,:,2] = bgra[:,:,0]  # B
    alpha = bgra[:,:,3]
    return rgb, alpha


def _save(rgb, alpha, path):
    """保存 RGB + alpha 为 PNG"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    bgra = np.zeros((rgb.shape[0], rgb.shape[1], 4), dtype=np.uint8)
    bgra[:,:,0] = rgb[:,:,2]  # R→B
    bgra[:,:,1] = rgb[:,:,1]  # G→G
    bgra[:,:,2] = rgb[:,:,0]  # B→R
    bgra[:,:,3] = alpha
    cv2.imwrite(path, bgra)


def _gen_neon():
    """霓虹紫 — 颜色反转 + 高饱和紫调"""
    rgb, alpha = _load_base()
    # 反色
    inverted = 255 - rgb.astype(float)
    # 紫调：增强 R 和 B，压 G
    result = np.zeros_like(inverted)
    result[:,:,0] = np.clip(inverted[:,:,0] * 1.4, 0, 255)  # R
    result[:,:,1] = np.clip(inverted[:,:,1] * 0.5, 0, 255)  # G 压低
    result[:,:,2] = np.clip(inverted[:,:,2] * 1.3, 0, 255)  # B
    # 增强对比度
    result = np.clip((result - 128) * 1.5 + 128, 0, 255).astype(np.uint8)
    return result, alpha.copy()


def _gen_fire():
    """烈焰金 — 色相偏移到金红 + 高饱和"""
    rgb, alpha = _load_base()
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(float)
    # 红色相→金色/橙色 (0→25, 170→15)
    hsv[:,:,0] = (hsv[:,:,0] * 0.3 + 10) % 180
    hsv[:,:,1] = np.clip(hsv[:,:,1] * 1.6, 0, 255)
    hsv[:,:,2] = np.clip(hsv[:,:,2] * 1.2, 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    return result, alpha.copy()


def _gen_ocean():
    """深海蓝 — 大幅度蓝调偏移"""
    rgb, alpha = _load_base()
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(float)
    # 蓝色相
    hsv[:,:,0] = (hsv[:,:,0] + 70) % 180
    hsv[:,:,1] = np.clip(hsv[:,:,1] * 1.3, 0, 255)
    hsv[:,:,2] = np.clip(hsv[:,:,2] * 0.9, 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    # 叠加渐变
    grad = np.linspace(0.6, 1.0, CANVAS_H).reshape(CANVAS_H, 1, 1)
    result = np.clip(result.astype(float) * grad, 0, 255).astype(np.uint8)
    return result, alpha.copy()


def _gen_forest():
    """翡翠绿 — 绿色相 + 对比增强"""
    rgb, alpha = _load_base()
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(float)
    # 绿色相
    hsv[:,:,0] = (hsv[:,:,0] + 40) % 180
    hsv[:,:,1] = np.clip(hsv[:,:,1] * 1.4, 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    # 锐化
    blur = cv2.GaussianBlur(result, (0,0), 3)
    result = cv2.addWeighted(result, 1.8, blur, -0.8, 0)
    result = np.clip(result, 0, 255).astype(np.uint8)
    return result, alpha.copy()


GENERATORS = {
    "neon":   ("霓虹紫", _gen_neon),
    "fire":   ("烈焰金", _gen_fire),
    "ocean":  ("深海蓝", _gen_ocean),
    "forest": ("翡翠绿", _gen_forest),
}


def generate_all(output_dir):
    variants = []
    for key, (name, gen) in GENERATORS.items():
        rgb, alpha = gen()
        path = os.path.join(output_dir, f"border_{key}_v1.png")
        _save(rgb, alpha, path)
        variants.append({"key": key, "name": name, "path": path})
        print(f"  [{name}] {path}")
    return variants


if __name__ == "__main__":
    out = "D:/project/demo/img/borders/styled"
    print(f"生成边框变体到 {out}...")
    generate_all(out)
