你接手的是一个游戏广告素材工厂项目，位于 D:\project\demo\libtv-cli\。

## 项目目标

输入一条精修游戏广告视频 → AI 自动识别并拆解视频中的叠加素材（特效、文字动画、贴纸、蒙层等）→ 按每种素材的风格批量生成变体 → 生成动画版本 → 存入素材库 → 最终与原始游戏画面批量合成出片。

## 当前进度

已完成到"素材库填充"阶段。实际跑通了一次完整流程：输入老虎机广告视频（16.5秒），成功生成了 7 类共 20 个静态素材 PNG 和 21 个动画 MP4，存在 `D:\project\demo\img\materials_output\`。

### 素材库结构

```
img/materials_output/
├── _analysis.json                    # qwen-vl-max 视频分析结果
├── text_animations/
│   ├── 胜利金额提示/    [3 PNG + 5 MP4]
│   ├── 剩余免费轮次/    [3 PNG + 3 MP4]
│   └── 大奖标题动画/    [3 PNG + 3 MP4]
├── stickers/wild金元宝贴纸/          [3 PNG + 3 MP4]
├── effects/龙形倍数特效/             [3 PNG + 3 MP4]
├── overlays/胜利爆炸蒙层/            [3 PNG + 3 MP4]
└── others/真人反应画面/              [2 PNG + 2 MP4]
```

## 下一步：compose.py 批量合成

这是**唯一还没做的核心功能**。需要：

1. 读取素材库里的动画 MP4
2. 以原始游戏画面视频为背景
3. 将素材叠加到画面指定位置（素材分析结果里有 position 字段）
4. 支持批量排列组合——同一个素材类型随机选不同变体，位置微调，出多条不同广告

素材的分析描述（位置、动画、颜色）在 `_analysis.json` 里，静帧在素材库各子目录，动画在 `animated/` 子目录。

## 技术栈

- Python 3.11，项目在 `D:\project\demo\libtv-cli\`
- API: DashScope 原生 multimodal API (key: `sk-4ccb71fd7bb145fda45c0013c1f795f4`，base: `https://dashscope.aliyuncs.com`)
- 依赖: requests, opencv-python, numpy
- 视频合成建议用 opencv 或 ffmpeg

## 已知限制

- **公司防火墙限制大请求体**（>1.5MB 会 SSL 超时），跟 API 通信时控制请求体大小
- **免费账户 QPS 低**（每分钟 2-3 次），API 调用间隔至少 15 秒
- 项目里 `api.py` 的 POST/GET 已加了重试逻辑

## 关键文件

| 文件 | 作用 |
|------|------|
| `libtv_cli/remix.py` | 编排引擎（分析→生图→动画→入库全流程） |
| `libtv_cli/vision.py` | 抽帧 + qwen-vl-max 素材分析 |
| `libtv_cli/images.py` | qwen-image-max 生图 |
| `libtv_cli/animate.py` | wan2.5-i2v 图生视频（带动画变化库） |
| `libtv_cli/videos.py` | 视频生成 + task 轮询 |
| `libtv_cli/api.py` | HTTP 封装 + 鉴权 |
| `img/materials_output/_analysis.json` | 上次分析结果（含素材位置、动画描述） |

## 运行环境

```bash
cd D:\project\demo\libtv-cli
export DASHSCOPE_API_KEY="sk-4ccb71fd7bb145fda45c0013c1f795f4"
export DASHSCOPE_BASE_URL="https://dashscope.aliyuncs.com"
```

测试: `python -m unittest discover tests/ -v`（43 个）
