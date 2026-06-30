#!/usr/bin/env python3
"""下载生成结果 — 从会话中提取并下载所有图片/视频"""

import argparse
import json
import sys

from libtv_cli.download import download_from_session, download_files


def main():
    parser = argparse.ArgumentParser(
        description="下载会话中生成的图片/视频到本地",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  libtv-download SESSION_ID
  libtv-download SESSION_ID --output-dir ~/Desktop/my_project
  libtv-download SESSION_ID --prefix "storyboard"
  libtv-download --urls URL1 URL2 URL3 --output-dir ./output
        """,
    )
    parser.add_argument(
        "session_id", nargs="?", default="",
        help="会话 ID，自动提取该会话所有生成结果的 URL",
    )
    parser.add_argument(
        "--urls", nargs="+", default=[],
        help="直接指定要下载的 URL 列表（不需要 session_id）",
    )
    parser.add_argument(
        "--output-dir", default="",
        help="输出目录（默认 ~/Downloads/libtv_results/）",
    )
    parser.add_argument(
        "--prefix", default="",
        help="文件名前缀（如 'storyboard' → storyboard_01.png）",
    )
    parser.add_argument(
        "--workers", type=int, default=5,
        help="并行下载线程数（默认 5）",
    )
    args = parser.parse_args()

    if args.urls and not args.session_id:
        result = download_files(
            args.urls,
            output_dir=args.output_dir,
            prefix=args.prefix,
            workers=args.workers,
        )
    elif args.session_id:
        result = download_from_session(
            args.session_id,
            output_dir=args.output_dir,
            prefix=args.prefix,
            workers=args.workers,
        )
    else:
        print("错误：请提供 session_id 或 --urls", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
