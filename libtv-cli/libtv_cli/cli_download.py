#!/usr/bin/env python3
"""下载生成结果 — 从 URL 列表批量下载图片/视频"""

import argparse
import json
import sys

from libtv_cli.download import download_files


def main():
    parser = argparse.ArgumentParser(
        description="从 URL 列表批量下载图片/视频",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  libtv-download --urls https://xxx.png https://yyy.mp4
  libtv-download --urls URL1 URL2 --output-dir ~/Desktop/project
  libtv-download --urls URL1 URL2 --prefix "storyboard"
  libtv-download --urls URL1 URL2 --workers 10
        """,
    )
    parser.add_argument(
        "--urls", nargs="+", required=True,
        help="要下载的文件 URL 列表",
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

    result = download_files(
        args.urls,
        output_dir=args.output_dir,
        prefix=args.prefix,
        workers=args.workers,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))

    if result.get("errors"):
        print(f"警告：{len(result['errors'])} 个文件下载失败", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
