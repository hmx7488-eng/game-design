# LibTV CLI

**AI 图片/视频生成命令行工具 (DashScope 后端)**

通过 DashScope OpenAI 兼容接口 + 原生 API，支持文生图、图片编辑、文生视频、图生视频。

## 安装

```bash
cd libtv-cli
pip install -e .
```

## 依赖

- Python >= 3.9
- `requests>=2.25`
- `openai>=1.0`

## 前置要求

```bash
export DASHSCOPE_API_KEY="your-dashscope-api-key"
```

可选配置：
- `DASHSCOPE_BASE_URL`：API 地址，默认 `https://dashscope-intl.aliyuncs.com`
  - 国内站：`https://dashscope.aliyuncs.com`
  - 国际站：`https://dashscope-intl.aliyuncs.com`

## CLI 命令

| 命令 | 功能 | 模式 |
|------|------|------|
| `libtv-image` | AI 图片生成 | 同步 |
| `libtv-video` | AI 视频生成 | 异步（轮询） |
| `libtv-task` | 查询/等待视频任务 | — |
| `libtv-upload` | 上传参考文件 | 同步 |
| `libtv-download` | 从 URL 批量下载 | — |

## 使用示例

### 1. 文生图

```bash
libtv-image "一只赛博朋克的猫"

# 指定模型和尺寸
libtv-image "夕阳下的海滩" --model qwen-image-plus --size 1664*928

# 负向提示词 + 种子
libtv-image "产品渲染图" --negative-prompt "blurry, low quality" --seed 42

# 无水印
libtv-image "商业素材" --no-prompt-extend
```

### 2. 图片编辑（参考图）

```bash
# 先上传参考图
libtv-upload ./reference.png
# → {"id": "file-xxx", ...}

# 使用参考图编辑
libtv-image "把背景换成森林" --model qwen-image-edit-max --ref-image https://xxx
```

### 3. 文生视频

```bash
# 生成视频并等待完成
libtv-video "一只猫在雨中漫步"

# 指定模型和时长
libtv-video "城市夜景延时" --model wan2.2-t2v-plus --duration 10 --timeout 300

# 仅提交任务，不等待（异步模式）
libtv-video "..." --no-wait
# → {"task_id": "abc-123", "status": "PENDING"}

# 稍后查询/等待
libtv-task abc-123 --wait
```

### 4. 图生视频

```bash
libtv-video "让这张图动起来" --model wan2.5-i2v-preview --ref-image https://xxx.png
```

### 5. 批量下载

```bash
libtv-download --urls https://xxx.png https://yyy.mp4 --output-dir ./results --prefix "output"
```

## 可用模型

### 图片生成 (OpenAI 兼容)
| 模型 | 类型 | 最大分辨率 |
|------|------|-----------|
| `qwen-image-max` | 文生图 | 1664×928 |
| `qwen-image-plus` | 文生图 | 1664×928 |
| `qwen-image` | 文生图 | 1664×928 |
| `qwen-image-2.0-pro` | 文生图+编辑 | 2048×2048 |
| `qwen-image-edit-max` | 图片编辑 | 2048×2048 |
| `z-image-turbo` | 文生图(快速) | 2048×2048 |

### 视频生成 (原生 API)
| 模型 | 类型 |
|------|------|
| `wan2.5-t2v-preview` | 文生视频 (推荐) |
| `wan2.2-t2v-plus` | 文生视频 (专业) |
| `wanx2.1-t2v-turbo` | 文生视频 (快速) |
| `wan2.5-i2v-preview` | 图生视频 (推荐) |
| `wan2.2-i2v-plus` | 图生视频 (专业) |
| `wan2.2-kf2v-flash` | 首尾帧生视频 |

查看完整模型列表：`libtv-video --list-models`

## 典型工作流

### 图片生成
```
libtv-image "描述" --model qwen-image-max
→ 同步返回 {"images": [{"url": "https://..."}]}
→ libtv-download --urls <url> --output-dir ./output
```

### 视频生成
```
libtv-video "描述" --model wan2.5-t2v-preview
→ 等待轮询（stderr 输出进度点）
→ 完成后输出 {"video_url": "https://..."}
→ libtv-download --urls <video_url> --output-dir ./videos
```

### 图片编辑
```
libtv-upload ./ref.png
→ {"id": "file-xxx", ...}
libtv-image "修改描述" --model qwen-image-edit-max --ref-image <url>
→ libtv-download --urls <url>
```

## 从 v1 迁移

v2.0.0 重大变更：

| v1 (liblib.tv) | v2 (DashScope) |
|----------------|----------------|
| `LIBTV_ACCESS_KEY` | `DASHSCOPE_API_KEY` |
| `libtv-create` | `libtv-image` / `libtv-video` |
| `libtv-query` | `libtv-task` |
| `libtv-project` | 已移除 |
| session 轮询 | 同步（图）/ task 轮询（视频） |

## License

MIT
