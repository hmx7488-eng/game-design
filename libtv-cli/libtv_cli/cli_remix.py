#!/usr/bin/env python3
"""素材拆解 + 二创 + 入库 — 一条命令完成"""

import argparse
import json
import sys

from libtv_cli.remix import remix


def main():
    parser = argparse.ArgumentParser(
        description="广告视频素材拆解 → AI 二创 → 批量入库",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
环境变量:
  DASHSCOPE_API_KEY   必填

工作流:
  1. qwen-vl-max 分析视频，识别所有叠加素材
  2. qwen-image 按每种素材风格批量生成变体
  3. 按类型存入本地素材库

示例:
  # 完整流程
  libtv-remix ad_video.mp4

  # 指定输出目录
  libtv-remix ad_video.mp4 --output-dir ~/my_material_library

  # 用已有分析结果跳过分析（只做生成）
  libtv-remix ad_video.mp4 --skip-analysis --analysis-json ./_analysis.json

  # 指定生成模型和尺寸
  libtv-remix ad_video.mp4 --image-model qwen-image-plus --size 1664*928

输出结构:
  ~/libtv_materials/
  ├── _analysis.json           # 视频分析结果
  ├── effects/                 # 特效库
  │   └── glow_flash/
  │       ├── glow_flash_01.png
  │       └── ...
  ├── text_animations/         # 文字动画库
  ├── stickers/                # 贴纸边框库
  ├── transitions/             # 转场库
  ├── overlays/                # 蒙层库
  └── others/                  # 其他
        """,
    )
    parser.add_argument("video", help="广告视频文件路径")
    parser.add_argument(
        "--output-dir", "-o", default="",
        help="素材库输出根目录（默认 ~/libtv_materials/）",
    )
    parser.add_argument(
        "--vision-model", default="qwen-vl-max",
        help="视频分析模型（默认 qwen-vl-max）",
    )
    parser.add_argument(
        "--image-model", default="qwen-image-2.0-pro",
        help="素材生成模型（默认 qwen-image-2.0-pro）",
    )
    parser.add_argument(
        "--size", default="1024*1024",
        help="素材图片尺寸（默认 1024*1024）",
    )
    parser.add_argument(
        "--skip-analysis", action="store_true",
        help="跳过视频分析，直接使用已有分析结果",
    )
    parser.add_argument(
        "--analysis-json", default="",
        help="已有的分析结果 JSON 文件路径（配合 --skip-analysis）",
    )
    parser.add_argument(
        "--animate", action="store_true",
        help="生成静态素材后，自动用 wan2.5-i2v 生成动画版本",
    )
    parser.add_argument(
        "--animate-model", default="wan2.5-i2v-preview",
        help="动画模型（默认 wan2.5-i2v-preview）",
    )
    args = parser.parse_args()

    result = remix(
        video_path=args.video,
        output_dir=args.output_dir,
        vision_model=args.vision_model,
        image_model=args.image_model,
        image_size=args.size,
        skip_analysis=args.skip_analysis,
        analysis_json=args.analysis_json,
        animate=args.animate,
        animate_model=args.animate_model,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))

    if result["generated_total"] == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
