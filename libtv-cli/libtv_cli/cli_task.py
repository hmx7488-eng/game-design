#!/usr/bin/env python3
"""查询/等待视频任务 — DashScope 异步 task 管理"""

import argparse
import json
import sys

from libtv_cli.videos import poll_video_task, wait_for_video


def main():
    parser = argparse.ArgumentParser(
        description="查询或等待 DashScope 视频生成任务",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
环境变量:
  DASHSCOPE_API_KEY   必填
  DASHSCOPE_BASE_URL  可选

示例:
  libtv-task abc-123              # 查询一次
  libtv-task abc-123 --wait       # 轮询直到完成
  libtv-task abc-123 --wait --poll-interval 10 --timeout 300
        """,
    )
    parser.add_argument("task_id", help="任务 ID")
    parser.add_argument(
        "--wait", action="store_true",
        help="轮询等待直到完成",
    )
    parser.add_argument(
        "--poll-interval", type=int, default=5,
        help="轮询间隔秒数（默认 5）",
    )
    parser.add_argument(
        "--timeout", type=int, default=600,
        help="超时秒数（默认 600）",
    )
    parser.add_argument("--output", "-o", default="", help="输出 JSON 文件路径")
    args = parser.parse_args()

    if args.wait:
        result = wait_for_video(
            args.task_id,
            poll_interval=args.poll_interval,
            timeout=args.timeout,
        )
    else:
        result = poll_video_task(args.task_id)

    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
    print(output)

    if not args.wait and result["status"] not in ("SUCCEEDED", "FAILED"):
        print(
            f"任务仍在 {result['status']} 状态，使用 --wait 轮询",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
