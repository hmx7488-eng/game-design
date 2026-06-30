#!/usr/bin/env python3
"""生图 CLI — 调用 DashScope OpenAI 兼容接口生成图片"""

import argparse
import json
import sys

from libtv_cli.images import generate_image


def main():
    parser = argparse.ArgumentParser(
        description="AI 图片生成（DashScope 后端）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
环境变量:
  DASHSCOPE_API_KEY   必填
  DASHSCOPE_BASE_URL  可选，默认 https://dashscope-intl.aliyuncs.com

可用模型:
  qwen-image-max, qwen-image-plus, qwen-image
  qwen-image-2.0-pro, qwen-image-2.0 (支持编辑)
  qwen-image-edit-max, qwen-image-edit-plus, qwen-image-edit
  z-image-turbo

示例:
  libtv-image "一只赛博朋克的猫"
  libtv-image "夕阳下的海滩" --model qwen-image-plus --size 1664*928
  libtv-image "把背景换成森林" --model qwen-image-edit-max --ref-image https://xxx.png
        """,
    )
    parser.add_argument("prompt", help="图片描述")
    parser.add_argument("--model", default="qwen-image-max", help="模型 ID（默认 qwen-image-max）")
    parser.add_argument("--n", type=int, default=1, help="生成数量（默认 1）")
    parser.add_argument("--size", default="1024*1024", help="尺寸 W*H（默认 1024*1024）")
    parser.add_argument("--negative-prompt", default="", help="负向提示词")
    parser.add_argument("--seed", type=int, default=None, help="随机种子")
    parser.add_argument("--no-prompt-extend", action="store_true", help="禁用智能提示词扩写")
    parser.add_argument("--watermark", action="store_true", help="添加水印")
    parser.add_argument("--ref-image", default="", help="参考图 URL（用于图编辑）")
    parser.add_argument("--ref-strength", type=float, default=0.0, help="编辑强度 0.0-1.0")
    parser.add_argument("--output", "-o", default="", help="输出 JSON 文件路径")
    args = parser.parse_args()

    result = generate_image(
        prompt=args.prompt,
        model=args.model,
        n=args.n,
        size=args.size,
        negative_prompt=args.negative_prompt,
        seed=args.seed,
        prompt_extend=not args.no_prompt_extend,
        watermark=args.watermark,
        ref_image_url=args.ref_image,
        ref_strength=args.ref_strength,
    )

    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"结果已写入 {args.output}", file=sys.stderr)
    print(output)


if __name__ == "__main__":
    main()
