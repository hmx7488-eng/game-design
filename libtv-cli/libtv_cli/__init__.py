"""
LibTV CLI — AI 图片/视频生成命令行工具 (DashScope 后端)

通过 DashScope OpenAI 兼容接口 + 原生 API，支持：
- 文生图（qwen-image-max / qwen-image-plus / qwen-image-2.0-pro / z-image-turbo）
- 图片编辑（qwen-image-edit-max / qwen-image-2.0-pro 参考图编辑）
- 文生视频（wan2.2 / wan2.5 系列，异步 task 轮询）
- 图生视频（参考图驱动）
- 广告视频素材拆解 + AI 二创 + 批量入库（qwen-vl-max 视觉分析）
"""

__version__ = "2.1.0"
