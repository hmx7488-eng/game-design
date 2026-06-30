# 游戏广告视频 AI 边框合成项目 — 接手提示词

## 项目概述

这是一个**游戏广告视频自动合成工具**，用于生成竖屏（9:16, 720×1280）广告视频。核心流程是：**AI 生成装饰边框 → 色键抠出游戏窗口 → 三层合成（游戏视频 + 边框 + 动画素材）**。

---

## 当前任务（最高优先级）

### 实现方案 A：色键绿幕抠窗

**问题**：当前 `apply_window()` 用硬矩形裁切透明窗口，把伸入游戏区域的龙头、花纹等装饰元素切断。查看 `D:\project\demo\img\0\03.png` 可见龙头被截断。

**方案 A 思路**：
1. 修改 AI 生成 prompt，让 AI 把游戏窗口区域填成纯亮绿色 `#00FF00`
2. 生成后用 `green_screen_to_alpha()` 把绿色像素转成 alpha=0（透明），非绿色→alpha=255
3. 装饰元素即使伸入窗口也是原色，自然保留
4. 不再需要 `detect_window_by_ai()` 和 `apply_window()`

**需要改的文件**：`ai_border_gen.py`（改 prompt + 后处理函数）。`compose.py` 不用改，`_detect_window_from_alpha()` 自然兼容。

---

## 完整文件地图

```
D:\project\demo\
├── .env                              # API 密钥（已配置）
├── ai_border_gen.py                  # AI 边框生成管线 v2（★ 需要改）
├── detect_windows.py                 # AI 窗口检测辅助（方案A后可废弃）
├── run_compose.py                    # 合成入口脚本
├── test_vision_v2.py                 # 视觉分析测试
├── HANDOFF_PROMPT.md                 # 这份文件本身
│
├── libtv_cli\                        # Python 包（项目根在 libtv-cli\）
│   └── libtv_cli\
│       ├── api.py                    # DashScope API 封装（HTTP + 鉴权重试）
│       ├── images.py                 # qwen-image-max 图像生成
│       ├── vision.py                 # qwen-vl-max 视觉分析（视频抽帧+素材识别）
│       ├── compose.py                # 三层合成引擎 v9（★ 核心）
│       ├── border.py                 # 边框提取
│       ├── remix.py                  # 编排引擎（分析→生图→动画→入库）
│       ├── animate.py                # wan2.5-i2v 图生视频
│       ├── videos.py                 # 视频生成 + task 轮询
│       └── border_generator.py       # 批量边框生成器
│
├── tests\
│   └── test_compose.py               # 80 个单元测试
│
├── img\
│   ├── raw\龙形边框风格图.png         # 参考风格图（龙形边框）
│   ├── ex02.mp4                      # 源游戏视频（竖屏老虎机）
│   ├── 0\03.png                      # ★ 问题帧：龙头被硬矩形切掉
│   ├── borders\
│   │   ├── border_v1_ref.png         # 手动提取的参考边框
│   │   ├── border_v2_frame247.png
│   │   ├── border_v3_frame120.png
│   │   ├── ai\                       # AI 生成的边框
│   │   │   ├── border_ai_v1.png      # RGB（无 alpha）
│   │   │   ├── border_ai_v1_rgba.png # RGBA（硬矩形窗口，有问题）
│   │   │   ├── border_ai_v2.png
│   │   │   └── border_ai_v2_rgba.png
│   │   └── styled\                   # 之前的风格变体（另一条线）
│   │       ├── border_jade_v1~v3.png
│   │       ├── border_gold_v1~v3.png
│   │       ├── border_purple_v1~v3.png
│   │       ├── border_crimson_v1~v3.png
│   │       ├── border_neon_v1.png
│   │       ├── border_fire_v1.png
│   │       ├── border_ocean_v1.png
│   │       └── border_forest_v1.png
│   ├── materials_output_v3\          # 动画素材池（用于合成 Layer 3）
│   ├── ad_template_v7.json           # 合成模板（已移除 game_window 字段）
│   └── test_ai_border_v1.mp4         # 最新合成输出（495帧, 21.2MB）
│
└── backend\                          # FastAPI 后端（另一条线，暂不关注）
    └── app\
        ├── main.py, config.py, database.py, models.py, task_manager.py
        ├── routers\ (templates, borders, compose, tasks, pipeline, materials, stats, ws)
        └── services\ (border_service, compose_service, material_service, pipeline_service)
```

---

## API 凭证与环境

`.env` 文件内容：
```
DASHSCOPE_API_KEY=sk-4ccb71fd7bb145fda45c0013c1f795f4
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com
```

- **图像生成**：`qwen-image-max`，通过 `libtv_cli/images.py` → `generate_image()` 调用
- **视觉分析**：`qwen-vl-max`，通过 `libtv_cli/api.py` → `post()` 直接调 multimodal API
- **API 端点**：`/api/v1/services/aigc/multimodal-generation/generation`
- **注意**：国内站 base URL，不是国际站

### API 模块详解 (`libtv_cli/api.py`, 134 行)

| 函数 | 作用 |
|------|------|
| `get_api_key()` | 从环境变量读 key，未设置直接 `sys.exit(1)` |
| `get_base_url()` | 从环境变量读 base URL |
| `post(path, json_body)` | POST 请求，3 次重试（ConnectionError/ReadTimeout/SSLError），10s/20s/30s 退避 |
| `_raise_for_error(resp)` | **非 200 直接 `sys.exit(1)`** ⚠️ |

**关键坑**：`_raise_for_error()` 遇到任何 HTTP 错误（包括 429）都 `sys.exit(1)`，不是抛异常。`ai_border_gen.py` 的 `generate_one_border()` 里 `except SystemExit: raise` 把 SystemExit 重新抛出，所以 429 限流**确实会触发重试**（SystemExit 被 except Exception 之外的逻辑捕获）。

### 图像生成模块 (`libtv_cli/images.py`, 95 行)

```python
generate_image(prompt, model='qwen-image-max', n=1, size='1024*1024',
               negative_prompt='', seed=None, prompt_extend=True,
               watermark=False, ref_image_url='', ref_strength=0.0)
```
- `prompt_extend=True` 会让 API 自动扩写 prompt
- 返回 `{model, images: [{url}], usage: {image_count}}`

### 视觉分析模块 (`libtv_cli/vision.py`, 206 行)

- `analyze_video(video_path)`：抽帧 → qwen-vl-max 分析素材 → 返回 `{materials: [...], overall_style: ""}`
- `_extract_frames()`：均匀抽取最多 8 帧，JPEG 压缩 (~30-80KB/帧)
- `_call_vision_api()`：发送多张图 + 文本 prompt 到 multimodal API

---

## `ai_border_gen.py` 详解（305 行，需要改）

### 当前流程
```
Step 1: analyze_reference()  → qwen-vl-max 分析参考图风格 → 返回英文描述
Step 2: generate_borders()   → 用 4 个 VARIANTS 颜色主题 + qwen-image-max 生图
Step 3: detect_window_by_ai() → qwen-vl-max 识别窗口坐标 → 返回 (x,y,w,h)
Step 4: apply_window()       → 硬矩形裁切透明窗口 → 输出 RGBA PNG
```

### 4 个颜色变体 (line 60-65)
```python
VARIANTS = [
    "Color theme: warm gold and crimson, imperial luxury style",
    "Color theme: cool jade green and gold, eastern elegance style",
    "Color theme: royal purple and silver, modern noble style",
    "Color theme: deep ocean blue and coral gold, vibrant contrast style",
]
```

### generate_one_border() (line 68-114)
- 4 次指数退避重试 429：20s → 40s → 60s → 120s
- `except SystemExit: raise` — SystemExit 穿透（_raise_for_error 的 sys.exit(1)）
- `except Exception` — 普通异常也重试，最终返回 None
- 输出：`OUT_DIR/border_ai_v{idx}.png`

### detect_window_by_ai() (line 138-204)
- 3 次重试
- 发图给 qwen-vl-max，要求返回 JSON `{"x","y","width","height"}`
- 正则提取 JSON，合理性检查（w>100, h>100）
- 失败回退到默认居中 85% 窗口

### apply_window() (line 208-262)
- **问题函数**：硬矩形 `rgba[y:y+h, x:x+w, 3] = 0`
- 带 feather 羽化（边缘渐变）
- 输出 RGBA PNG（BGRA 格式保存）
- 打印边距信息 L/R/T/B

---

## `compose.py` 详解（693 行，不需要大改）

### 三层合成模型
```
Layer 1 (底层): 游戏视频 → 缩放到窗口尺寸
Layer 2 (中层): 边框 RGBA PNG → alpha 混合（alpha=1 显示边框，alpha=0 露出游戏）
Layer 3 (顶层): 动画素材 → 色键抠除 + alpha-aware 混合 + 边缘柔化
```

### 关键函数速查表

| 函数 | 行号 | 作用 | 参数 |
|------|------|------|------|
| `_adaptive_chroma_key()` | 37-98 | 素材色键抠除（黑底→alpha） | `bg_threshold=6, softness=20, hard_cutoff=0.06, morph_erode=4, morph_dilate=3` |
| `_feather_alpha()` | 101-106 | alpha 高斯模糊柔化 | `blur_ksize` |
| `_soft_edge_mask()` | 109-132 | 四边几何渐变遮罩，消除方形轮廓 | `margin_ratio=0.06` |
| `_screen_blend()` | 139-167 | Screen/Additive 混合（光效/粒子） | `strength=0.85` |
| `_normal_blend()` | 170-197 | Normal alpha 叠加（文字/标题） | `strength=0.9` |
| `_overlay_blend()` | 200-232 | Overlay 混合（贴纸/图标） | `strength=0.8` |
| `_soft_light_blend()` | 235-270 | Soft Light 混合（全屏蒙层） | `strength=0.5` |
| `_blend_frame()` | 281-286 | 融合模式分发器 | 支持 screen/normal/overlay/soft_light |
| `_calc_fade()` | 289-300 | ease 曲线淡入淡出 | `fade_in=0.3, fade_out=0.4` |
| `_parse_region()` | 306-339 | 区域名→像素坐标 | 支持 9 种区域 + offset |
| `_detect_window_from_alpha()` | 346-372 | 从 alpha 通道检测透明窗口 | 返回 (x,y,w,h) |
| `_load_material_pool()` | 379-399 | 加载素材池 MP4 列表 | category_filter 筛选 |
| `MaterialPlayer` | 402-454 | 素材循环播放器 | 支持 FPS 转换 |
| `compose()` | 461-670 | **主函数**：三层合成入口 | seed 控制随机素材选择 |
| `batch_compose()` | 677-693 | 批量合成多条变体 | count=5 |

### compose() 流程详解 (line 461-670)
1. 加载边框 RGBA PNG → 提取 alpha 通道
2. 若无 `game_window` → `_detect_window_from_alpha()` 自动检测
3. 打开游戏视频 → 按 FPS 换算帧索引
4. 遍历每个素材 slot → `_load_material_pool()` 随机选素材 → `MaterialPlayer` 播放
5. 逐帧合成：
   - 读游戏帧 → resize 到窗口 → 放入画布
   - `border_rgb * alpha + game * (1-alpha)` 混合
   - 每个 slot 色键抠除 + alpha resize + feather + 软边 → blend
6. mp4v 编码输出

---

## 合成模板 `ad_template_v7.json`

```json
{
  "duration": 16.5,
  "fps": 30.0,
  "canvas": {"width": 720, "height": 1280},
  "feather": 5,
  "slots": [
    {"name":"金币飘落", "type":"sticker",     "region":"top-bar",           "start":0.2, "dur":6.0, "scale":0.22, "alpha":0.75, "blend":"screen"},
    {"name":"大奖标题", "type":"text_animation","region":"window-top-left",   "start":0.8, "dur":4.0, "scale":0.35, "alpha":0.95, "blend":"normal"},
    {"name":"龙形特效", "type":"effect",        "region":"window-top-right",  "start":5.5, "dur":4.5, "scale":0.25, "alpha":0.80, "blend":"screen"},
    {"name":"胜利金额", "type":"text_animation","region":"window-bottom-left","start":10.5,"dur":4.5, "scale":0.30, "alpha":0.92, "blend":"normal"},
    {"name":"爆炸高潮", "type":"overlay",       "region":"window-center",    "start":12.0,"dur":3.5, "scale":0.70, "alpha":0.45, "blend":"screen"}
  ]
}
```

**注意**：模板中**已无 `game_window` 字段**，compose 会从边框 alpha 自动检测。

---

## 方案 A 具体实施步骤

### 改动 1：`ai_border_gen.py` — 修改生成 prompt

```python
# generate_one_border() 中的 full_prompt 改为:
full_prompt = (
    f"Mobile game advertising border frame design, 9:16 portrait format (720x1280). "
    f"{style_prompt} | {variant_prompt}. "
    f"The central area (where game footage goes) MUST be filled with solid bright green "
    f"color #00FF00 — this is a chroma key placeholder. This green area should cover "
    f"roughly 55-65% of the canvas height and be centered. "
    f"ALL decorative elements (dragons, patterns, ornaments, frame edges) MUST be drawn "
    f"in their natural intended colors — do NOT paint decorations green. "
    f"Decorative elements may extend INTO the green area naturally — they keep their "
    f"original colors. The green is ONLY for empty background. "
    f"Professional game ad quality."
)
```

### 改动 2：`ai_border_gen.py` — 新增 `green_screen_to_alpha()` 函数

```python
def green_screen_to_alpha(image_path, output_path=None, tolerance=40, feather=3):
    """
    将绿幕边框 RGB 转为 RGBA，绿色→透明，其他→不透明。
    使用 HSV 色彩空间检测绿色，带容差和边缘羽化。
    """
    if output_path is None:
        output_path = image_path.replace('.png', '_rgba.png')
    
    img = cv2.imread(image_path)
    if img is None:
        return None
    
    # HSV 绿色检测
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower_green = (40, 40, 40)         # H=40°~80° 覆盖绿色范围
    upper_green = (80, 255, 255)
    green_mask = cv2.inRange(hsv, lower_green, upper_green)
    
    # 形态学清理
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_CLOSE, kernel)
    
    # alpha 通道：绿色→0，非绿→255
    alpha = 255 - green_mask  # 反转
    
    # 羽化柔化边缘
    if feather > 0:
        k = feather * 2 + 1
        alpha = cv2.GaussianBlur(alpha, (k, k), 0)
    
    # 组合 RGBA (BGRA)
    bgra = np.dstack([img, alpha])
    cv2.imwrite(output_path, bgra)
    
    return output_path
```

### 改动 3：`ai_border_gen.py` — 修改主流程

```python
# 主流程中 Step 3-4 替换为：
for b in borders:
    print(f'\n抠绿: {os.path.basename(b)}')
    result = green_screen_to_alpha(b)
    if result:
        final.append(result)
```

移除 `detect_window_by_ai()` 和 `apply_window()` 调用。这两个函数可以保留在文件里但不再被主流程调用。

### 改动 4：`run_compose.py` — 更新边框路径

```python
compose(
    'D:/project/demo/img/ex02.mp4',
    'D:/project/demo/img/borders/ai/border_ai_v1_rgba.png',  # 绿幕处理后的
    template,
    'D:/project/demo/img/materials_output_v3',
    'D:/project/demo/img/test_ai_border_v1.mp4',
    seed=42
)
```

### 验证标准
1. 生成的新 RGBA 边框：窗口区域 alpha=0，装饰元素不透明
2. 合成后检查 `D:\project\demo\img\0\03.png` 同类帧：龙头、花纹完整
3. `pytest tests/test_compose.py -v` 80 个测试全部通过

---

## 已解决的过往问题

1. ✅ **窗口对称性**：AI 检测 + alpha 自动检测的窗口都完美居中（left==right margin）
2. ✅ **合成管线打通**：80 测试通过，test_ai_border_v1.mp4 生成成功（495帧, 21.2MB）
3. ✅ **alpha 自动检测**：`_detect_window_from_alpha()` 免手动坐标配置
4. ✅ **Feather 管道重排（v9）**：先 resize alpha 到展示分辨率再做 feather，避免缩放后 feather <1px 失效
5. ✅ **Alpha-aware 混合（v8）**：素材透明像素不污染背景
6. ✅ **Chroma key 硬化（v8）**：hard_cutoff + morph 消除残留暗影和方形轮廓
7. ✅ **素材库填充**：remix.py 已完成 7 类共 20 个静态素材 + 21 个动画素材的生成

---

## 已知的坑

1. **AI 生成的绿色不精确**：生图模型对 `#00FF00` 精确控制有限，HSV 容差建议 30-50
2. **API 429 限流**：`generate_one_border()` 有重试但 `_raise_for_error()` 直接 `sys.exit(1)`。重试逻辑中 `except SystemExit: raise` 会让 SystemExit 穿透——但这可能在 `post()` 层面就退出进程，不会回到 `generate_one_border()` 的 except 块。实际行为需要测试验证
3. **自动模式分类器**：Claude Code 内不能直接运行调用 API 的脚本，需用户手动在终端运行
4. **中文终端乱码**：PowerShell 显示问题，不影响功能
5. **项目根路径混淆**：`libtv-cli\` 是 Python 包根，但 `ai_border_gen.py` 等脚本在 `demo\` 下运行，`sys.path.insert(0, 'D:/project/demo/libtv-cli')` 来处理导入

---

## 运行命令

```bash
cd D:\project\demo

# 生成新边框（绿幕版）
python ai_border_gen.py

# 合成测试
python run_compose.py

# 运行测试
cd D:\project\demo\libtv-cli
python -m pytest tests/test_compose.py -v
```

---

## 未来可能的方向

1. 支持 16:9 横屏边框（当源视频是 16:9 时）
2. 用户选择 9:16 还是 16:9 格式
3. 更多边框变体（v3, v4 还未生成）
