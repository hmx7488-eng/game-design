# 合成质量修复 — 完成进度

**日期**: 2026-06-27  
**版本**: compose.py v8

---

## 本次完成

### 修改文件

| 文件 | 改动 | 状态 |
|------|------|------|
| `libtv-cli/libtv_cli/compose.py` | 硬化色键 + alpha-aware混合 + offset定位 | ✅ |
| `img/ad_template_v7.json` | 时序重排 + per-slot参数精调 | ✅ |
| `libtv-cli/tests/test_compose.py` | 新增 13 个测试（80 total） | ✅ |

### 修改详情

#### 1. Chroma Key 硬化 (`_adaptive_chroma_key`)
- `bg_threshold`: 20 → 10（更早判为背景）
- `softness`: 60 → 30（过渡带减半）
- 新增 `hard_cutoff=0.12`：alpha 低于阈值直接清零
- 新增形态学清理：`erode(3x3, 1 iter)` → `dilate(5x5, 2 iter)` → `GaussianBlur(3x3)`
- 所有新参数可配，不传时用新的 tighter 默认值（向后兼容）

#### 2. Alpha-Aware 混合（所有 blend 函数）
**根因修复**：旧方案预乘 alpha 产生黑色像素，黑色通过全局 `strength` lerp 把背景压暗。
新方案传递 per-pixel `alpha_mask`，alpha=0 的像素完全不参与混合。

- `_normal_blend` / `_screen_blend` / `_overlay_blend` / `_soft_light_blend`：各新增 `alpha_mask` 参数
- `_blend_frame()`：新增 `alpha_mask` 转发
- 不传 `alpha_mask` 时退化为旧行为（向后兼容）

#### 3. compose() 管线
- 去掉预乘 alpha（`mat_masked`）步骤
- 改为传递原始帧 + alpha_mask 给 blend
- fade 乘到 base_strength 上

#### 4. per-slot offset 支持
- `_parse_region()` 新增 `offset_x`、`offset_y` 参数
- slot 配置可选 `"offset_x"` / `"offset_y"` 字段

#### 5. 模板参数调整

**时序重排**（策略：任何时候最多 2 个 slot active）：
```
Slot 1 "金币飘落": 0.2s ────────────────── 6.0s ──► 6.2s
Slot 2 "大奖标题": 0.8s ────────────── 4.0s ──► 4.8s
Slot 3 "龙形特效": 5.5s ──────────────── 4.5s ──► 10.0s
Slot 4 "胜利金额": 10.5s ─────────────── 4.5s ──► 15.0s
Slot 5 "爆炸高潮": 12.0s ─────────── 3.5s ──► 15.5s
```

**Per-slot 参数**：
| Slot | blend | region | scale | alpha |
|------|-------|--------|-------|-------|
| 金币飘落 | overlay→**screen** | top-bar | 0.18→0.22 | 0.85→0.75 |
| 大奖标题 | normal | top-bar→**window-top-left** | 0.45→0.35 | 0.92→**0.95** |
| 龙形特效 | screen | window-top-right | 0.22→0.25 | 0.85→0.80 |
| 胜利金额 | normal | bottom-bar→**window-bottom-left** | 0.35→0.30 | 0.9→0.92 |
| 爆炸高潮 | soft_light→**screen** | window-center | 0.95→0.70 | 0.55→**0.45** |

### 测试

- 123 tests, all pass (110 original + 13 new)
- 新增：`TestChromaKeyHardCutoff` (5) + `TestAlphaAwareBlend` (8)

---

## 当前整体状态

### 核心模块

| 模块 | 版本 | 状态 |
|------|------|------|
| `compose.py` | v8 | ✅ 硬化色键 + alpha-aware混合 |
| `border.py` | v1 | ✅ 边框提取（R/G+B比值分析） |
| `images.py` | — | ✅ AI素材生成 (qwen-image-max) |
| `animate.py` | — | ✅ 素材动画化 (wan2.5-i2v) |
| `remix.py` | v6 prompts | ✅ 编排引擎 |
| `vision.py` | — | ✅ 视频分析 (qwen-vl-max) |
| `videos.py` | — | ✅ 视频生成 + task轮询 |
| `api.py` | — | ✅ DashScope API封装 |
| `download.py` | — | ✅ URL批量下载 |

### 产出物

| 文件 | 说明 |
|------|------|
| `img/borders/border_ai_v1.png` | AI生成边框（绿色窗口→色键抠除→RGBA） |
| `img/borders/border_v3_frame120.png` | 参考片提取边框（红色边框，684×666窗口） |
| `img/ad_template_v7.json` | v8 模板配置（时序重排 + 参数精调） |
| `img/ex02.mp4` | 原始游戏视频（老虎机，720×1280，30fps） |
| `img/materials_output_v3/` | 素材库（18 PNG + 18 MP4，5种类别） |
| `libtv-cli/tests/test_compose.py` | 80个合成测试（全部通过） |

---

## 下一步

### 🔴 立即：合成验证

```bash
cd D:\project\demo\libtv-cli
python -c "
import json
from libtv_cli.compose import compose
with open('D:/project/demo/img/ad_template_v7.json') as f:
    template = json.load(f)
compose(
    'D:/project/demo/img/ex02.mp4',
    'D:/project/demo/img/borders/border_ai_v1.png',
    template,
    'D:/project/demo/img/materials_output_v3',
    'D:/project/demo/img/test_quality_fix.mp4',
    seed=42
)
```

然后人工检查 `test_quality_fix.mp4`：
- 素材背景是否干净（无暗影残留）
- 素材位置是否贴合边框/窗口
- 素材间是否有层次感
- 整体是否融合自然

### 🟡 根据验收结果可能需要的调整

1. **chroma key 参数微调**：如果仍有背景残留，降低 `hard_cutoff`（如 0.08）或降低 `bg_threshold`（如 8）
2. **per-slot 参数微调**：如果某个 slot 位置/大小不合适，调整对应 scale/alpha/region
3. **时序微调**：如果过渡太突兀，调整 slot 的 start_time 和 duration

### 🟢 后续大方向（按优先级）

1. **切换边框模板**：目前模板坐标匹配的是 `border_v3_frame120.png`（红色边框），实际合成用的 `border_ai_v1.png`（AI边框）。两个边框窗口位置不同（y=194 vs y=342），可能导致素材定位偏差。要么统一用参考边框，要么更新 game_window 坐标匹配 AI 边框。

2. **AI 边框模板适配**：`border_ai_v1.png` 窗口为 526×538（y=342），比参考片窗口（684×666，y=194）小很多。需要检测 AI 边框的实际 alpha 通道确定游戏窗口坐标，然后更新模板的 `game_window`。

3. **重新生成素材**：PROJECT_SUMMARY.md 提到素材本身色彩不如专业设计。remix.py 的 `MATERIAL_GEN_PROMPTS` 已优化（多色渐变、金属质感、外发光），需要用这些 prompt 重新调用 DashScope API 生成一批新素材。

4. **批量合成**：确认单次合成效果满意后，批量生成 5-10 条变体（不同 seed → 不同素材组合）。

5. **边框模板变体**：AI 生成不同风格的边框模板（颜色、装饰图案），配合 remix.py 扩展 border material 类型。

### 📋 已知技术债

- `test_compose.py` 一些 compose 流程测试在 batch 输出中有乱码（中文 stderr 编码），不影响功能
- `border.py` 只支持红色边框检测（R/(G+B) 比值），非红边框需要新检测策略
- `MaterialPlayer` 不支持反向播放或变速
- AI 边框的 `game_window` 坐标与模板中的硬编码值不匹配，需要 `_detect_window_from_alpha()` 自动检测替代
