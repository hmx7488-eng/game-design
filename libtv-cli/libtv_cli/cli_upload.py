#!/usr/bin/env python3
"""上传文件到 DashScope"""

import argparse
import json
import sys

from libtv_cli.files import upload_file


def main():
    parser = argparse.ArgumentParser(
        description="上传图片或视频文件到 DashScope",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
环境变量:
  DASHSCOPE_API_KEY   必填
  DASHSCOPE_BASE_URL  可选，默认 https://dashscope-intl.aliyuncs.com

示例:
  libtv-upload /path/to/image.png
  libtv-upload /path/to/video.mp4
        """,
    )
    parser.add_argument("file", help="要上传的图片或视频文件路径")
    parser.add_argument(
        "--purpose", default="vision",
        help="上传用途（默认 vision）",
    )
    args = parser.parse_args()

    data = upload_file(args.file, purpose=args.purpose)

    # DashScope /v1/files 返回格式: { id, filename, bytes, created_at, object }
    file_id = data.get("id", "")
    if not file_id:
        print("错误：未返回文件 ID", file=sys.stderr)
        sys.exit(1)

    out = {
        "id": file_id,
        "filename": data.get("filename", ""),
        "bytes": data.get("bytes", 0),
        "created_at": data.get("created_at", 0),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
