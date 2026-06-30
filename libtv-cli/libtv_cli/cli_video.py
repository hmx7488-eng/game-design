#!/usr/bin/env python3
"""生视频 CLI — DashScope 原生异步 API"""

import argparse
import json
import sys

from libtv_cli.videos import create_video_task, wait_for_video, list_models


def main():
    parser = argparse.ArgumentParser(
        description="AI 视频生成（DashScope 异步 API）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
环境变量:
  DASHSCOPE_API_KEY   必填
  DASHSCOPE_BASE_URL  可选，默认 https://dashscope-intl.aliyuncs.com

可用模型:
  wan2.5-t2v-preview  文生视频 (推荐)
  wan2.2-t2v-plus     文生视频 (专业)
  wanx2.1-t2v-turbo   文生视频 (快速)
  wan2.5-i2v-preview  图生视频 (推荐)
  wan2.2-i2v-plus     图生视频 (专业)
  wan2.2-kf2v-flash   首尾帧生视频

示例:
  libtv-video "一只猫在雨中漫步"
  libtv-video "城市夜景延时" --model wan2.2-t2v-plus --duration 10
  libtv-video "根据参考图生成" --model wan2.5-i2v-preview --ref-image https://xxx.png
  libtv-video "..." --no-wait              # 仅提交，不等待
        """,
    )
    parser.add_argument("prompt", help="视频描述")
    parser.add_argument(
        "--model", default="wan2.5-t2v-preview",
        help="模型 ID（默认 wan2.5-t2v-preview）",
    )
    parser.add_argument("--size", default="1280*720", help="分辨率（默认 1280*720）")
    parser.add_argument("--duration", type=int, default=5, help="时长秒数（默认 5）")
    parser.add_argument("--negative-prompt", default="", help="负向提示词")
    parser.add_argument("--seed", type=int, default=None, help="随机种子")
    parser.add_argument("--ref-image", default="", help="参考图 URL（图生视频）")
    parser.add_argument(
        "--no-wait", action="store_true",
        help="仅提交任务不等待，输出 task_id 后退出",
    )
    parser.add_argument(
        "--poll-interval", type=int, default=5,
        help="轮询间隔秒数（默认 5）",
    )
    parser.add_argument(
        "--timeout", type=int, default=600,
        help="超时秒数（默认 600）",
    )
    parser.add_argument("--list-models", action="store_true", help="列出可用模型")
    parser.add_argument("--output", "-o", default="", help="输出 JSON 文件路径")
    args = parser.parse_args()

    if args.list_models:
        models = list_models()
        print(json.dumps(models, ensure_ascii=False, indent=2))
        return

    # 提交任务
    task = create_video_task(
        prompt=args.prompt,
        model=args.model,
        size=args.size,
        duration=args.duration,
        negative_prompt=args.negative_prompt,
        seed=args.seed,
        ref_image_url=args.ref_image,
    )

    if args.no_wait:
        output = json.dumps(task, ensure_ascii=False, indent=2)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
        print(output)
        return

    # 等待完成
    result = wait_for_video(
        task["task_id"],
        poll_interval=args.poll_interval,
        timeout=args.timeout,
    )

    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
    print(output)

    if result["status"] != "SUCCEEDED":
        sys.exit(1)


if __name__ == "__main__":
    main()
