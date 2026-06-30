#!/usr/bin/env python3
"""批量合成广告视频"""
import argparse, json, os, sys

from libtv_cli.compose import batch_compose


def main():
    parser = argparse.ArgumentParser(description="批量合成广告视频变体")
    parser.add_argument("--background", required=True, help="原始游戏视频路径")
    parser.add_argument("--template", required=True, help="合成模板 JSON")
    parser.add_argument("--materials", required=True, help="素材库根目录")
    parser.add_argument("--output-dir", default="./ad_output", help="输出目录")
    parser.add_argument("--count", type=int, default=5, help="生成变体数量")
    args = parser.parse_args()

    with open(args.template, "r", encoding="utf-8") as f:
        template = json.load(f)

    results = batch_compose(
        background_path=args.background,
        template=template,
        materials_dir=args.materials,
        output_dir=args.output_dir,
        count=args.count,
    )

    print(f"\n完成: {len(results)} 个变体 → {args.output_dir}")
    for r in results:
        print(f"  {r}")


if __name__ == "__main__":
    main()
