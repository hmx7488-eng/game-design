#!/usr/bin/env python3
"""上传图片/视频到 OSS"""

import argparse
import json
import sys

from libtv_cli.upload import upload_file


def main():
    parser = argparse.ArgumentParser(
        description="上传图片或视频文件到 OSS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
环境变量:
  LIBTV_ACCESS_KEY  必填，Bearer 鉴权
  OPENAPI_IM_BASE 或 IM_BASE_URL  可选，默认 https://im.liblib.tv

示例:
  libtv-upload /path/to/image.png
  libtv-upload /path/to/video.mp4
        """,
    )
    parser.add_argument("file", help="要上传的图片或视频文件路径")
    args = parser.parse_args()

    data = upload_file(args.file)
    oss_url = data.get("url", "")

    if not oss_url:
        print("错误：未返回 OSS 地址", file=sys.stderr)
        sys.exit(1)

    print(json.dumps({"url": oss_url}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
