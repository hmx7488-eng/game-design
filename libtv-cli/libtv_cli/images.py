"""
图片生成模块 — DashScope 原生 multimodal generation API

POST /api/v1/services/aigc/multimodal-generation/generation

支持的模型:
  - qwen-image-max / qwen-image-plus / qwen-image
  - qwen-image-2.0-pro / qwen-image-2.0  (支持编辑)
  - qwen-image-edit-max / qwen-image-edit-plus / qwen-image-edit
  - z-image-turbo
"""

from .api import post

MULTIMODAL_API = "/api/v1/services/aigc/multimodal-generation/generation"


def generate_image(
    prompt: str,
    model: str = "qwen-image-max",
    n: int = 1,
    size: str = "1024*1024",
    negative_prompt: str = "",
    seed: int = None,
    prompt_extend: bool = True,
    watermark: bool = False,
    ref_image_url: str = "",
    ref_strength: float = 0.0,
) -> dict:
    """
    生成图片（原生 multimodal generation API）。

    参数:
        prompt:           文字描述
        model:            模型 ID
        n:                生成数量
        size:             尺寸 (W*H，如 1024*1024)
        negative_prompt:  负向提示词
        seed:             随机种子
        prompt_extend:    是否开启智能提示词扩写
        watermark:        是否添加水印
        ref_image_url:    参考图 URL（用于图编辑）
        ref_strength:     编辑强度 0.0-1.0

    返回:
        { model, images: [{url}], usage: {image_count} }
    """
    # 构建消息内容
    content_parts = []
    if ref_image_url:
        content_parts.append({"image": ref_image_url})
    content_parts.append({"text": prompt})

    body = {
        "model": model,
        "input": {
            "messages": [
                {"role": "user", "content": content_parts}
            ]
        },
        "parameters": {
            "size": size,
            "n": n,
            "prompt_extend": prompt_extend,
            "watermark": watermark,
        },
    }
    if negative_prompt:
        body["parameters"]["negative_prompt"] = negative_prompt
    if seed is not None:
        body["parameters"]["seed"] = seed
    if ref_image_url and ref_strength > 0:
        body["parameters"]["ref_strength"] = ref_strength

    resp = post(MULTIMODAL_API, body)

    output = resp.get("output", {})
    choices = output.get("choices", [])
    usage = resp.get("usage", {})

    images = []
    for choice in choices:
        msg = choice.get("message", {})
        for item in msg.get("content", []):
            if "image" in item:
                images.append({"url": item["image"]})

    return {
        "model": model,
        "images": images,
        "usage": {
            "image_count": usage.get("image_count", len(images)),
        },
    }
