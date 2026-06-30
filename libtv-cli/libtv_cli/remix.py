"""
素材拆解 + AI 二创 + 入库 — 编排模块

工作流：
  1. 分析广告视频 → 得到素材描述列表
  2. 逐类生成新素材（保持风格一致，内容变体）
  3. 按类型存入本地素材库
  4. (可选) 素材动画化 — 生成短视频片段
"""

import json
import os
import sys
import time

from .vision import analyze_video
from .images import generate_image
from .download import download_files
from .animate import animate_material_batch


# ── 素材类型 → 生成 Prompt 模板 ─────────────────────

MATERIAL_GEN_PROMPTS = {
    "effect": (
        "游戏广告特效素材，{style_description}。"
        "颜色：{color_palette}，使用2-3种高饱和颜色叠加，色彩层次丰富。"
        "动画：{animation}。"
        "纯黑背景（#000000），特效元素充满画面、边缘清晰。"
        "极高对比度，发光元素明亮夺目，添加外发光光晕(outer glow)，"
        "粒子效果使用多种颜色混合。"
        "适合用 screen/additive 模式叠加到视频上。"
    ),
    "text_animation": (
        "游戏广告文字动画素材，{style_description}。"
        "颜色：{color_palette}，文字主体用亮色，描边用对比色，"
        "添加渐变金属质感(gradient metallic texture)。"
        "动画：{animation}。"
        "纯黑背景（#000000），文字边缘锐利，高饱和度亮色。"
        "文字加粗描边(outline stroke)，内发光(inner glow)，"
        "背景点缀彩色粒子或光点增加视觉层次。"
        "不要半透明效果，文字要实色、高饱和。"
        "适合用 normal blend 模式叠加到视频上。"
    ),
    "sticker": (
        "游戏广告贴纸/边框素材，{style_description}。"
        "颜色：{color_palette}，使用金色/玫瑰金等金属色，"
        "多色渐变，高光反射(high specular highlight)。"
        "位置：{position}。"
        "纯黑背景（#000000），贴纸主体居中、边界明确。"
        "极高饱和度，3D金属质感，边缘高光描边，"
        "添加微小彩色光点或闪烁粒子围绕主体。"
        "适合叠加到视频上。"
    ),
    "transition": (
        "游戏广告转场效果素材，{style_description}。"
        "颜色：{color_palette}，多色渐变过渡，至少2-3种颜色。"
        "动画：{animation}。"
        "纯黑背景（#000000），转场元素从中间向外扩散。"
        "极高对比度，光效层次丰富，添加粒子碎片和光晕。"
    ),
    "overlay": (
        "游戏广告蒙层/遮罩素材，{style_description}。"
        "颜色：{color_palette}，多色混合渐变，冷暖对比。"
        "纯黑背景（#000000），蒙层纹理/光效覆盖全画面。"
        "亮度层次丰富，高光区域明显且色彩鲜艳，"
        "暗部保留细节不纯黑，整体高饱和。"
        "适合用 soft_light 模式叠加到视频上。"
    ),
    "other": (
        "游戏广告装饰素材，{style_description}。"
        "颜色：{color_palette}，色彩鲜艳丰富，多色搭配。"
        "动画：{animation}。"
        "纯黑背景（#000000），装饰元素主体突出、色彩鲜明。"
        "高对比度高饱和，金属光泽或霓虹光效。"
        "适合叠加到视频上的装饰元素。"
    ),
}

_DEFAULT_PROMPT = (
    "游戏广告素材，{style_description}。"
    "颜色：{color_palette}，多色高饱和，色彩层次丰富。"
    "纯黑背景（#000000），主体突出，高对比度。"
    "适合叠加到视频上。"
)


def _build_gen_prompt(material: dict, overall_style: str) -> str:
    """为素材类型构建图生图的 prompt"""
    template = MATERIAL_GEN_PROMPTS.get(
        material.get("type", "other"), _DEFAULT_PROMPT
    )
    return template.format(
        style_description=material.get("style_description", ""),
        color_palette=material.get("color_palette", ""),
        animation=material.get("animation", "静态"),
        position=material.get("position", "居中"),
        overall_style=overall_style,
    )


def _sanitize_name(name: str) -> str:
    """将名称转为安全的文件夹名"""
    safe = "".join(c if c.isalnum() or c in "._- " else "_" for c in name)
    return safe.strip().replace(" ", "_").lower() or "unnamed"


# ── 主流程 ────────────────────────────────────────────

def remix(
    video_path: str,
    output_dir: str = "",
    vision_model: str = "qwen-vl-max",
    image_model: str = "qwen-image-2.0-pro",
    image_size: str = "1024*1024",
    skip_analysis: bool = False,
    analysis_json: str = "",
    animate: bool = False,
    animate_model: str = "wan2.5-i2v-preview",
) -> dict:
    """
    一键素材拆解 + 二创 + 入库。

    参数:
        video_path:     广告视频文件路径
        output_dir:     素材库输出根目录（默认 ~/libtv_materials/）
        vision_model:   视频分析模型
        image_model:    素材生成模型
        image_size:     素材图片尺寸
        skip_analysis:  跳过分析，直接用 analysis_json
        analysis_json:  已有的分析结果 JSON 文件路径
        animate:        生成后自动动画化素材
        animate_model:  动画模型

    返回:
        { output_dir, materials_count, generated_total, library }
    """
    output_dir = output_dir or os.path.expanduser("~/libtv_materials")

    # ── Step 1: 分析视频 ──
    if skip_analysis and analysis_json:
        with open(analysis_json, "r", encoding="utf-8") as f:
            analysis = json.load(f)
    else:
        analysis = analyze_video(video_path, model=vision_model)

        # 保存分析结果
        os.makedirs(output_dir, exist_ok=True)
        analysis_path = os.path.join(output_dir, "_analysis.json")
        with open(analysis_path, "w", encoding="utf-8") as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        print(f"分析结果已保存: {analysis_path}", file=sys.stderr)

    materials = analysis.get("materials", [])
    overall_style = analysis.get("overall_style", "")

    if not materials:
        print("错误：未识别到任何素材", file=sys.stderr)
        return {
            "output_dir": output_dir,
            "materials_count": 0,
            "generated_total": 0,
            "library": {},
        }

    # ── Step 2: 逐类生成新素材 ──
    library = {}
    total_generated = 0
    max_retries = 5
    base_delay = 15  # 基础间隔秒数，免费账户 QPS 很低

    for material in materials:
        mat_type = material.get("type", "other")
        mat_name = material.get("name", "unnamed")
        count = min(material.get("count_suggestion", 5), 3)  # 免费账户限制每类最多3个
        folder = os.path.join(output_dir, f"{mat_type}s", _sanitize_name(mat_name))

        prompt = _build_gen_prompt(material, overall_style)

        print(
            f"\n生成 [{mat_type}] {mat_name} × {count}...",
            file=sys.stderr,
        )
        print(f"  Prompt: {prompt[:100]}...", file=sys.stderr)

        urls = []
        for i in range(count):
            success = False
            for attempt in range(max_retries):
                try:
                    result = generate_image(
                        prompt,
                        model=image_model,
                        n=1,
                        size=image_size,
                        prompt_extend=True,
                        seed=None,
                    )
                    for img in result.get("images", []):
                        urls.append(img["url"])
                    success = True
                    break
                except SystemExit:
                    # api.py 限流/错误时 sys.exit(1)
                    delay = max(30, base_delay * (2 ** attempt))
                    print(
                        f"  限流，{delay}s 后重试 (第 {attempt+1}/{max_retries} 次)...",
                        file=sys.stderr,
                    )
                    time.sleep(delay)
                except Exception as e:
                    print(f"  第 {i+1}/{count} 生成失败: {e}", file=sys.stderr)
                    break

            if not success:
                print(f"  第 {i+1}/{count} 最终失败，跳过", file=sys.stderr)
                continue

            # 每张图之间延迟
            if i < count - 1:
                time.sleep(base_delay)

        # 每类素材之间额外休息
        time.sleep(2)

        # 下载到对应素材库目录
        if urls:
            dl_result = download_files(
                urls,
                output_dir=folder,
                prefix=_sanitize_name(mat_name),
            )
            downloaded = dl_result.get("downloaded", [])
            library[f"{mat_type}/{_sanitize_name(mat_name)}"] = downloaded
            total_generated += len(downloaded)
            print(
                f"  ✓ 已入库 {len(downloaded)} 个 → {folder}",
                file=sys.stderr,
            )

            # ── Step 2b: 动画化 ──
            if animate and downloaded and material.get("animation"):
                anim_dir = os.path.join(folder, "animated")
                print(
                    f"  动画化 [{mat_type}] {mat_name} × {len(downloaded)}...",
                    file=sys.stderr,
                )
                anim_results = animate_material_batch(
                    downloaded,
                    animation_desc=material.get("animation", ""),
                    output_dir=anim_dir,
                    model=animate_model,
                )
                anim_key = f"{mat_type}/{_sanitize_name(mat_name)}/animated"
                library[anim_key] = [
                    r.get("video_path", "") for r in anim_results
                    if r.get("video_path")
                ]
        else:
            print(f"  ✗ 无素材生成", file=sys.stderr)
            library[f"{mat_type}/{_sanitize_name(mat_name)}"] = []

    # ── Step 3: 汇总 ──
    print(f"\n{'='*50}", file=sys.stderr)
    print(f"素材库: {output_dir}", file=sys.stderr)
    print(f"共 {len(materials)} 类素材，生成 {total_generated} 个文件", file=sys.stderr)

    return {
        "output_dir": output_dir,
        "materials_count": len(materials),
        "generated_total": total_generated,
        "library": library,
        "overall_style": overall_style,
    }
