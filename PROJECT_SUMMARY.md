# LibTV CLI — 项目摘要

## 目标

**游戏广告素材工厂**：输入一条精修广告视频 → AI 自动拆解叠加素材 → 批量生成风格一致的素材变体 + 动画 → 入库 → 与原始游戏画面批量组合出片。

## 已完成

### 项目反推 (v1.0 → v2.1)
- 从 liblib.tv Skill ZIP 反推完整的 Python CLI 项目
- 后端从 liblib.tv（session 轮询）切换为 DashScope 原生 multimodal API

### 核心模块

| 模块 | 功能 | 模型 | 版本 |
|------|------|------|------|
| `vision.py` | 视频抽帧→图片分析，识别叠加素材+动画描述 | qwen-vl-max | — |
| `images.py` | 根据素材描述批量生成风格一致的 PNG 变体 | qwen-image-max | — |
| `animate.py` | 静态 PNG + 随机动画变化 → 短视频片段 | wan2.5-i2v-preview | — |
| `remix.py` | 编排引擎：分析→生图→入库→动画化 | — | v6 prompts |
| `videos.py` | 视频生成 + task 轮询 | wan2.5-* | — |
| `download.py` | URL 批量下载 | — | — |
| **`compose.py`** | **三层合成引擎：游戏视频 + 边框模板 + 素材** | — | **v7** |
| **`border.py`** | **边框模板提取：窗口检测 + RGBA PNG 输出** | — | **v1** |
| `api.py` | DashScope API 封装（多模态生图/生视频/task） | — | — |

### CLI 命令

```bash
libtv-image      # 文生图
libtv-video      # 文生视频 / 图生视频
libtv-upload     # 上传文件
libtv-download   # 批量下载
libtv-task       # 视频任务查询
libtv-remix      # 一键：拆解→二创→入库 (--animate 加动画)
libtv-compose    # ★新增：批量合成广告视频
```

### 测试
- **110 个单元测试，全部通过**（108 → 110）
- 其中 `test_compose.py` 67 个测试（色键抠像、混合模式、羽化、淡入淡出、region定位、窗口检测、素材播放器、三层合成管线）

### compose.py v7 — 三层合成引擎（重新架构）

**架构变更（v6 → v7）：**

```
❌ v6: bg(参考片整帧) + chroma_key(素材) → blend → color_grade
✅ v7: game(ex02.mp4) + border(RGBA PNG) + materials(positioned) → output
```

**三层模型：**
```
Layer 3 (顶层): 动画素材  — region-based 定位，色键抠除，淡入淡出
Layer 2 (中层): 边框模板  — 静态 RGBA PNG，透明窗口露出游戏画面
Layer 1 (底层): 游戏视频  — ex02.mp4 缩放到窗口尺寸
```

**保留的 v6 功能：**
- `_adaptive_chroma_key()` — 黑底色键抠除
- `_feather_alpha()` — GaussianBlur 边缘柔化
- `_calc_fade()` — cubic ease 淡入淡出
- `MaterialPlayer` — 循环播放 + FPS 转换
- 4 种 blend 函数 — screen/normal/overlay/soft_light

**删除的功能：**
- `_spread_timing()` — 边框固定 layout，不压缩时序
- `_color_grade()` — 边框模板已有丰富色彩
- `_parse_position()` fullscreen — 不再有全屏叠加

**新增的功能：**
- `_parse_region()` — region-based 定位（top-bar/bottom-bar/left-strip/right-strip/window-*）
- `_detect_window_from_alpha()` — 从边框 PNG alpha 通道自动检测窗口
- 三层逐帧合成管线

### border.py v1 — 边框模板提取

- `detect_window_region(ref_video, sample_frames)` → (x, y, w, h)
  - R/(G+B) 比值分析，阈值 border>1.5, game<1.0
- `extract_border_template(ref_video, frame_idx, window_rect)` → RGBA ndarray
  - 窗口区域 alpha=0（透明），边框 alpha=255，3px feather
- `save_border_template(rgba, path)` → PNG 文件

### 模板系统 v7

`ad_template_v7.json` — region-based 定位 + game_window：
```json
{
  "duration": 16.5, "fps": 30.0,
  "canvas": {"width": 720, "height": 1280},
  "game_window": {"x": 36, "y": 194, "width": 684, "height": 666},
  "feather": 7,
  "slots": [
    {"name": "金币飘落", "region": "top-bar",     "blend": "overlay", ...},
    {"name": "大奖标题", "region": "top-bar",     "blend": "normal", ...},
    {"name": "龙形特效", "region": "window-top-right", "blend": "screen", ...},
    {"name": "胜利金额", "region": "bottom-bar",  "blend": "normal", ...},
    {"name": "爆炸高潮", "region": "window-center","blend": "soft_light", ...}
  ]
}
```

### 实际产出

| 阶段 | 产出 |
|------|------|
| 输入 | 老虎机广告 16.5s 参考片 `Lark20260625-151859.mp4` |
| 游戏视频 | 原始游戏录像 `ex02.mp4` 720×1280 30fps 23s |
| 边框模板 | `border_v3_frame120.png` — 帧#120 提取，窗口 684×666，边框 614px |
| 分析 | 7 类素材（胜利金额、金币贴纸、龙形特效、爆炸蒙层等） |
| 素材库 | v3: 18 PNG + 18 MP4 → `materials_output_v3/` |
| **合成 v7** | **`test_v7_borderV3.mp4` — 三层合成 495帧 22.5MB** |

## 剩余差距 & 下一步

### 代码侧已到天花板
后期调色只能放大已有色彩，不能凭空创造。v5 的 R 通道已接近参考片（R_range 145 vs 151），但 G/B 通道差距仍然显著（G_range 180 vs 244, B_range 193 vs 232）。

### 差距根源
AI 生成的素材本身色彩不如专业设计师手绘丰富。remix.py 中的 `MATERIAL_GEN_PROMPTS` 已针对 v6 优化（多色渐变、金属质感、外发光、粒子层次），新素材需要用这些 prompt **重新生成**才能真正补上 G/B 通道缺口。

### 推荐下一步
1. **重新生成素材**：用 v6 的优化 prompt 调用 DashScope API 重新生成一批素材
2. **重新合成**：新素材 + v5 compose 参数合成，预期 G/B 通道显著改善
3. **A/B 对比**：新旧素材合成的产出 vs 参考片

## 接口限制

| 限制 | 表现 | 应对 |
|------|------|------|
| 防火墙 | 大请求体（>~1.5MB）SSL 超时 | 抽帧 JPEG 压缩 40-150KB/帧 |
| 免费 QPS | 每分钟 2-3 次 | 15s 间隔 + 429 指数退避重试 |
| 视频分析 | 不支持直传视频 | 抽 8 帧图片分析 |
| 动画参数 | `img_url` 非 `first_frame_image` | 视频 URL 在 `output.video_url` |

## 素材库结构

```
materials_output_v2/
├── _analysis.json
├── text_animations/{胜利金额,剩余免费,大奖标题}/  [PNG + MP4]
├── stickers/wild金元宝贴纸/                       [PNG + MP4]
├── effects/龙形倍数特效/                          [PNG + MP4]
├── overlays/胜利爆炸蒙层/                         [PNG + MP4]
└── others/真人反应画面/                           [PNG + MP4]
```

## 关键经验

- **固定黑底色键**：自适应检测会被 frame-filling 特效误导（龙形特效填充画面边缘→检测到深蓝底）。AI prompt 已保证纯黑背景，直接 `bg_color=(0,0,0)` 是最可靠的方案
- **Alpha 过渡带**：`bg_threshold=20, softness=60` 创建宽的像素过渡区，配合 GaussianBlur(kernel=11) 消除硬边
- **调色力度克制**：`saturation=1.18, contrast=1.08` 是当前素材质量的平衡点——再大就放大噪点和边缘突变
- **抽帧替代直传**：公司网络限制大请求体，opencv 抽帧 JPEG 压缩后每帧 ~40-150KB 可稳定传输
- **确定性随机**：动画变化用 `Random(index*137+42)` 保证可复现
- **断点续传**：分析结果存 `_analysis.json`，重跑自动跳过已完成步骤
- **重试无处不在**：POST/GET/poll 全加了重试，应对不稳定网络
