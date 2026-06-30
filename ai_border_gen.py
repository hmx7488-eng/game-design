"""
AI 边框生成管线 v3 (方案A 色键抠窗)
1. 分析参考图风格 → 2. 生成 720×1280 品红幕边框 → 3. HSV + 最大轮廓 抠窗转 alpha
"""
import os, sys, base64, json, time, cv2, numpy as np, requests, re

os.environ['DASHSCOPE_API_KEY'] = 'sk-4ccb71fd7bb145fda45c0013c1f795f4'
os.environ['DASHSCOPE_BASE_URL'] = 'https://dashscope.aliyuncs.com'
sys.path.insert(0, 'D:/project/demo/libtv-cli')

from libtv_cli.api import post
from libtv_cli.images import generate_image

MULTIMODAL_API = '/api/v1/services/aigc/multimodal-generation/generation'
REF_IMAGE = 'D:/project/demo/img/raw/龙形边框风格图.png'
OUT_DIR = 'D:/project/demo/img/borders/ai'

CANVAS_W, CANVAS_H = 720, 1280


def download_to(url, path):
    """下载文件到本地"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with open(path, 'wb') as f:
        f.write(r.content)
    return path


# ═══════════════ Step 1: 分析参考图 ═══════════════
def analyze_reference():
    with open(REF_IMAGE, 'rb') as f:
        img_data = f.read()
    b64 = base64.b64encode(img_data).decode()
    data_url = f'data:image/png;base64,{b64}'

    body = {
        'model': 'qwen-vl-max',
        'input': {
            'messages': [{
                'role': 'user',
                'content': [
                    {'image': data_url},
                    {'text': '详细描述这张边框设计图的视觉风格。包括：色彩搭配、装饰元素形状（龙纹/几何/花纹）、材质质感、边框的粗细分布（等宽/不对称）、构图特点。用英文回答，作为 AI 图片生成的 prompt 使用，100-150 words。'}
                ]
            }]
        },
        'parameters': {'temperature': 0.3, 'max_tokens': 500}
    }

    resp = post(MULTIMODAL_API, body)
    content = resp['output']['choices'][0]['message']['content']
    text = ''.join(item.get('text', '') for item in content)
    print(f'[分析] {text[:200]}...')
    return text


# ═══════════════ Step 2: 生成边框（含限流重试） ═══════════════
VARIANTS = [
    "Color theme: warm gold and crimson, imperial luxury style",
    "Color theme: cool jade green and gold, eastern elegance style",
    "Color theme: royal purple and silver, modern noble style",
    "Color theme: deep ocean blue and coral gold, vibrant contrast style",
]


def generate_one_border(style_prompt, variant_prompt, idx, seed):
    """生成单张边框，带回退重试"""
    full_prompt = (
        f"Mobile game advertising border frame design, 9:16 portrait format (720x1280). "
        f"{style_prompt} | {variant_prompt}. "
        f"The central area (where game footage goes) MUST be filled with solid bright magenta "
        f"color #FF00FF — this is a chroma key placeholder. This magenta area should cover "
        f"roughly 55-65% of the canvas height and be centered. "
        f"ALL decorative elements (dragons, patterns, ornaments, frame edges) MUST be drawn "
        f"in their natural intended colors — do NOT paint decorations magenta. "
        f"Decorative elements may extend INTO the magenta area naturally — they keep their "
        f"original colors. The magenta is ONLY for the empty background placeholder. "
        f"Professional game ad quality."
    )

    max_retries = 4
    for attempt in range(max_retries):
        try:
            resp = generate_image(
                prompt=full_prompt,
                model='qwen-image-max',
                n=1,
                size='720*1280',
                seed=seed,
                prompt_extend=True,
                watermark=False
            )

            if resp.get('images'):
                url = resp['images'][0]['url']
                out_path = os.path.join(OUT_DIR, f'border_ai_v{idx}.png')
                download_to(url, out_path)
                return out_path
            else:
                print(f'  生成返回空: {resp}')
                return None

        except SystemExit:
            # API 层 _raise_for_error() 的 sys.exit(1) 会到这里
            # 不要穿透杀死整个进程，当作本次生成失败继续重试
            if attempt < max_retries - 1:
                wait = (attempt + 1) * 10
                print(f'  API 错误(SystemExit)，{wait}s 后重试 ({attempt+2}/{max_retries})...')
                time.sleep(wait)
            else:
                print(f'  最终失败(API错误)，跳过')
                return None
        except Exception as e:
            msg = str(e)
            if '429' in msg or 'Rate' in msg or 'Throttling' in msg:
                wait = min(120, (attempt + 1) * 20)
                print(f'  限流，等待 {wait}s 后重试 ({attempt+2}/{max_retries})...')
                time.sleep(wait)
            elif attempt < max_retries - 1:
                wait = (attempt + 1) * 5
                print(f'  错误: {msg[:80]}，{wait}s 后重试...')
                time.sleep(wait)
            else:
                print(f'  最终失败: {msg[:200]}')
                return None


def generate_borders(style_prompt, start_idx=1):
    """生成多个变体"""
    results = []
    for i, variant in enumerate(VARIANTS):
        idx = start_idx + i
        print(f'\n[生成 {idx}/4] {variant[:80]}...')

        path = generate_one_border(style_prompt, variant, idx, seed=idx * 42 + 7)
        if path:
            results.append(path)
            print(f'  保存: {path}')
        else:
            print(f'  跳过 v{idx}')

        if i < len(VARIANTS) - 1:
            time.sleep(3)  # 请求间隔

    return results


# ═══════════════ Step 3（方案 A）: 色键抠窗 ═══════════════
def chroma_key_to_alpha(image_path, output_path=None, color='magenta',
                        tolerance=25, feather=3, largest_only=True,
                        dilate_margin=8, min_size_ratio=0.82):
    """
    将色键边框 RGB 转为 RGBA，色键颜色→透明，其他→不透明。

    使用 HSV 色彩空间检测目标颜色。tolerance 控制 S/V 下限放宽。
    largest_only=True 时只保留面积最大的连通区域（窗口），过滤装饰中的零星色键色。
    dilate_margin: alpha mask 向外扩展像素数。
    min_size_ratio: game_window 至少占画布宽度的比例 (0.82 = 窗口 ≥590px)，
                    从品红区域中心向外扩展，保证游戏视频足够大。

    color 预设:
      - 'magenta': H 145-170, 品红 #FF00FF, 与中国风装饰无冲突
      - 'green':   H  40-80,  绿色 #00FF00, 可能误伤翡翠

    feather: alpha 通道高斯模糊核半径。
    返回 output_path，失败返回 None。
    """
    if output_path is None:
        output_path = image_path.replace('.png', '_rgba.png')

    img = cv2.imread(image_path)
    if img is None:
        print(f'  无法读取: {image_path}')
        return None

    # HSV 色彩范围
    color_presets = {
        'magenta': ((145, 60, 50), (170, 255, 255)),
        'green':   ((40,  60, 50), (80,  255, 255)),
    }
    if color not in color_presets:
        print(f'  未知色键颜色: {color}')
        return None

    (h_lo, s_lo, v_lo), (h_hi, s_hi, v_hi) = color_presets[color]

    # tolerance 放宽 S/V 下限
    s_lo = max(40, s_lo - tolerance)
    v_lo = max(30, v_lo - tolerance)

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower = (h_lo, s_lo, v_lo)
    upper = (h_hi, s_hi, v_hi)
    color_mask = cv2.inRange(hsv, lower, upper)

    if largest_only:
        # 只保留最大连通区域
        contours, _ = cv2.findContours(
            color_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            largest = max(contours, key=cv2.contourArea)
            color_mask = np.zeros_like(color_mask)
            cv2.drawContours(color_mask, [largest], -1, 255, -1)
        else:
            color_mask = np.zeros_like(color_mask)

    # 窗口透明区域向外扩展 dilate_margin 像素
    if dilate_margin > 0:
        d_kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (dilate_margin * 2 + 1, dilate_margin * 2 + 1))
        color_mask = cv2.dilate(color_mask, d_kernel, iterations=1)

    # 形态学闭运算: 填补内部小孔洞
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    color_mask = cv2.morphologyEx(color_mask, cv2.MORPH_CLOSE, kernel)

    # alpha: 色键区域→0(透明), 其他→255(不透明)
    alpha = 255 - color_mask

    # 羽化
    if feather > 0:
        k = feather * 2 + 1
        alpha = cv2.GaussianBlur(alpha, (k, k), 0)

    # ── 从 alpha 通道检测 game_window ──
    # "any" 法：某列只要有一个透明像素就属于窗口。装饰元素稀疏分布不会挤出整列。
    # 比 _detect_window_from_alpha() 的 row_mean 法和 mask 包围矩形都更鲁棒。
    canvas_w, canvas_h = img.shape[1], img.shape[0]
    transparent = alpha < 128
    t_rows = np.any(transparent, axis=1)
    t_cols = np.any(transparent, axis=0)

    if t_rows.any() and t_cols.any():
        y0 = int(np.where(t_rows)[0][0])
        y1 = int(np.where(t_rows)[0][-1] + 1)
        x0 = int(np.where(t_cols)[0][0])
        x1 = int(np.where(t_cols)[0][-1] + 1)
        w, h = x1 - x0, y1 - y0

        # min_size_ratio: 从中心扩展，保证窗口足够大
        cx, cy = x0 + w / 2, y0 + h / 2
        min_win = int(canvas_w * min_size_ratio)
        nw = max(w, min_win)
        nh = max(h, min_win)
        x0 = max(0, int(cx - nw / 2))
        y0 = max(0, int(cy - nh / 2))
        x1 = min(canvas_w, x0 + nw)
        y1 = min(canvas_h, y0 + nh)

        window_rect = {
            "x": x0, "y": y0,
            "width": x1 - x0,
            "height": y1 - y0,
        }
    else:
        window_rect = None

    # 保存窗口坐标 JSON
    json_path = output_path.replace('.png', '_window.json')
    with open(json_path, 'w') as jf:
        json.dump(window_rect, jf)
    print(f'  game_window (alpha any法): {window_rect}')

    # BGRA 保存
    bgra = np.dstack([img, alpha])
    cv2.imwrite(output_path, bgra)

    transparent_ratio = (alpha < 128).sum() / alpha.size
    print(f'  抠窗完成({color}): {transparent_ratio:.1%} 透明')

    return output_path


# 兼容旧调用名
def green_screen_to_alpha(image_path, output_path=None, tolerance=30, feather=3):
    """[DEPRECATED] 请使用 chroma_key_to_alpha(image_path, color='green', ...)"""
    return chroma_key_to_alpha(image_path, output_path, color='green',
                               tolerance=tolerance, feather=feather)


# ═══════════════ [DEPRECATED] Step 3: AI 识别窗口位置 ═══════════════
# 方案 A (绿幕抠窗) 上线后不再使用，保留用于回退和对比测试。
# 预计 v3 版本清理。
def detect_window_by_ai(image_path):
    """
    将生成的边框图发给 qwen-vl-max，让它识别游戏画面窗口位置。
    返回 (x, y, w, h) 或 None。
    """
    with open(image_path, 'rb') as f:
        img_data = f.read()
    b64 = base64.b64encode(img_data).decode()
    data_url = f'data:image/png;base64,{b64}'

    prompt = (
        "This is a 720x1280 mobile game ad border frame. "
        "Identify the rectangular inner area where game footage should be placed — "
        "this is the blank/dark/solid-color central region inside the decorative border. "
        "The window should be centered and fit naturally within the border's inner frame.\n\n"
        "Return ONLY a JSON object with the window coordinates in pixels:\n"
        '{"x": <left_edge>, "y": <top_edge>, "width": <pixels>, "height": <pixels>}\n\n'
        "The coordinates must make sense for a 720x1280 canvas. "
        "The window should be centered horizontally. "
        "Do not include any other text — ONLY the JSON."
    )

    body = {
        'model': 'qwen-vl-max',
        'input': {
            'messages': [{
                'role': 'user',
                'content': [
                    {'image': data_url},
                    {'text': prompt}
                ]
            }]
        },
        'parameters': {'temperature': 0.1, 'max_tokens': 200}
    }

    for attempt in range(3):
        try:
            resp = post(MULTIMODAL_API, body)
            content = resp['output']['choices'][0]['message']['content']
            text = ''.join(item.get('text', '') for item in content)

            # 尝试解析 JSON
            json_match = re.search(r'\{[^}]+\}', text)
            if json_match:
                coords = json.loads(json_match.group())
                x, y, w, h = int(coords['x']), int(coords['y']), int(coords['width']), int(coords['height'])

                # 合理性检查
                if 0 <= x < CANVAS_W and 0 <= y < CANVAS_H and w > 100 and h > 100:
                    # 确保窗口在画布内
                    w = min(w, CANVAS_W - x)
                    h = min(h, CANVAS_H - y)
                    return x, y, w, h

            print(f'  解析失败，原始响应: {text[:200]}')

        except (SystemExit, KeyboardInterrupt):
            raise
        except Exception as e:
            if attempt < 2:
                print(f'  窗口检测重试 ({attempt+2}/3): {e}')
                time.sleep(3)
            else:
                print(f'  窗口检测失败: {e}')

    return None


# ═══════════════ [DEPRECATED] Step 4: 裁切透明窗口 ═══════════════
# 方案 A (绿幕抠窗) 上线后不再使用，保留用于回退和对比测试。
def apply_window(image_path, x, y, w, h, feather=5):
    """
    在指定位置创建透明窗口，输出 RGBA PNG。
    feather: 羽化像素数
    """
    output_path = image_path.replace('.png', '_rgba.png')

    img = cv2.imread(image_path)
    if img is None:
        print(f'  无法读取: {image_path}')
        return None

    ih, iw = img.shape[:2]

    # 创建 RGBA
    rgba = np.zeros((ih, iw, 4), dtype=np.uint8)
    rgba[:, :, :3] = img
    rgba[:, :, 3] = 255

    # 窗口透明
    rgba[y:y+h, x:x+w, 3] = 0

    # 羽化过渡
    for d in range(feather):
        a = int(255 * (d + 1) / (feather + 1))
        fy1, fy2 = y - 1 - d, y + h + d
        fx1, fx2 = x - 1 - d, x + w + d

        if fy1 >= 0:
            rgba[fy1, max(0,x):min(iw,x+w), 3] = np.minimum(
                rgba[fy1, max(0,x):min(iw,x+w), 3], a)
        if fy2 < ih:
            rgba[fy2, max(0,x):min(iw,x+w), 3] = np.minimum(
                rgba[fy2, max(0,x):min(iw,x+w), 3], a)
        if fx1 >= 0:
            rgba[max(0,y):min(ih,y+h), fx1, 3] = np.minimum(
                rgba[max(0,y):min(ih,y+h), fx1, 3], a)
        if fx2 < iw:
            rgba[max(0,y):min(ih,y+h), fx2, 3] = np.minimum(
                rgba[max(0,y):min(ih,y+h), fx2, 3], a)

    # 保存 (cv2 期望 BGRA)
    bgra = np.zeros_like(rgba)
    bgra[:, :, 0] = rgba[:, :, 2]  # R→B
    bgra[:, :, 1] = rgba[:, :, 1]  # G→G
    bgra[:, :, 2] = rgba[:, :, 0]  # B→R
    bgra[:, :, 3] = rgba[:, :, 3]  # A→A
    cv2.imwrite(output_path, bgra)

    l_margin = x
    r_margin = iw - x - w
    t_margin = y
    b_margin = ih - y - h
    print(f'  窗口: x={x} y={y} w={w} h={h} L={l_margin} R={r_margin} T={t_margin} B={b_margin}')
    return output_path


# ═══════════════ 主流程 ═══════════════
if __name__ == '__main__':
    print('=== AI 边框生成管线 v3 (方案A 品红幕抠窗) ===\n')

    # Step 1: 分析参考图
    print('[Step 1] 分析参考图...')
    style = analyze_reference()

    # Step 2: 生成边框
    print(f'\n[Step 2] 生成 4 个边框变体...')
    borders = generate_borders(style)

    if not borders:
        print('错误：未能生成任何边框')
        sys.exit(1)

    # Step 3（方案 A）: 色键抠窗 → RGBA
    print(f'\n[Step 3] 品红幕抠窗 (chroma_key_to_alpha, largest_only)...')
    final = []
    for b in borders:
        print(f'\n处理: {os.path.basename(b)}')
        result = chroma_key_to_alpha(b, color='magenta')
        if result:
            final.append(result)
        else:
            print(f'  抠窗失败，跳过')

    print(f'\n=== 完成：{len(final)} 个 RGBA 边框 ===')
    for f in final:
        print(f'  {f}')

    # ═══════════════ [DEPRECATED] 旧方案: AI 识别窗口 + 硬裁切 ═══════════════
    # 方案 A (品红幕抠窗) 上线后不再使用，保留用于回退测试。
    # 如需回退：取消下方注释，并注释掉上面的 Step 3 色键抠窗。
    #
    # print(f'\n[Step 3-4] AI 识别窗口位置 + 裁切...')
    # final = []
    # for b in borders:
    #     print(f'\n处理: {os.path.basename(b)}')
    #     coords = detect_window_by_ai(b)
    #     if coords:
    #         result = apply_window(b, *coords)
    #         if result:
    #             final.append(result)
    #     else:
    #         print(f'  窗口检测失败，使用默认居中窗口')
    #         # 回退：居中 85% 窗口
    #         win_w = int(CANVAS_W * 0.85)
    #         win_h = win_w
    #         win_x = (CANVAS_W - win_w) // 2
    #         win_y = (CANVAS_H - win_h) // 2
    #         result = apply_window(b, win_x, win_y, win_w, win_h)
    #         if result:
    #             final.append(result)
    #
    # print(f'\n=== 完成：{len(final)} 个 RGBA 边框 ===')
    # for f in final:
    #     print(f'  {f}')
