# LibTV CLI

**liblib.tv AI 图片/视频生成命令行工具**

通过 agent-im OpenAPI 与 LibTV 平台交互，支持文生图、文生视频、图生视频、图片/视频编辑、风格迁移、视频续写、短剧/MV/TVC 等复杂创作。

## 安装

```bash
# 从源码安装
cd libtv-cli
pip install -e .

# 或直接使用（无需安装）
export PYTHONPATH=.
```

## 前置要求

```bash
export LIBTV_ACCESS_KEY="your-access-key"
```

可选配置：
- `OPENAPI_IM_BASE` 或 `IM_BASE_URL`：API 地址（默认 `https://im.liblib.tv`）

无需安装额外依赖，仅使用 Python 标准库。

## CLI 命令

| 命令 | 功能 |
|------|------|
| `libtv-create` | 创建会话 / 发送消息 |
| `libtv-query` | 查询会话进展 |
| `libtv-upload` | 上传图片/视频文件 |
| `libtv-download` | 下载生成结果 |
| `libtv-project` | 切换项目 |

## 使用示例

### 1. 生成图片/视频

```bash
# 创建会话并发送消息
libtv-create "生成一个赛博朋克风格的猫咪"

# 输出:
# {
#   "projectUuid": "aa3ba04c...",
#   "sessionId": "90f05e0c-...",
#   "projectUrl": "https://www.liblib.tv/canvas?projectId=aa3ba04c..."
# }
```

### 2. 轮询结果

```bash
# 首次查询（每隔 8 秒轮询一次）
libtv-query 90f05e0c-... --after-seq 0

# 增量拉取（用上次的最大 seq）
libtv-query 90f05e0c-... --after-seq 5

# 带项目地址
libtv-query 90f05e0c-... --project-id aa3ba04c...
```

### 3. 上传参考文件

```bash
# 上传参考图/视频
libtv-upload /path/to/reference.png

# 然后用 OSS URL 发编辑指令
libtv-create "把纸船换成爱心 参考视频：{oss_url}"
```

### 4. 下载结果

```bash
# 自动提取并下载
libtv-download 90f05e0c-...

# 指定输出目录和前缀
libtv-download 90f05e0c-... --output-dir ~/Desktop/project --prefix "storyboard"
```

### 5. 切换项目

```bash
libtv-project
```

## 典型工作流

```
1. libtv-create "用户描述"          → sessionId + projectUuid
2. libtv-query SESSION_ID (轮询)    → 检查 assistant 消息中的结果 URL
3. libtv-download SESSION_ID        → 批量下载到本地
4. 展示结果给用户 + projectUrl
```

## 支持模型

- Seedance 2.0
- Kling 3.0 / O3
- Wan 2.6
- NanoBanana
- Midjourney
- Seedream 5.0

## License

MIT
