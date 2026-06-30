"""测试 remix.py — 素材拆解 + 二创 + 入库"""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestBuildGenPrompt(unittest.TestCase):
    """测试 prompt 构建"""

    def test_effect_prompt(self):
        from libtv_cli.remix import _build_gen_prompt

        material = {
            "type": "effect",
            "style_description": "粒子爆炸光效，金色粒子从中心向外扩散",
            "color_palette": "金色+橙色",
            "animation": "扩散闪烁",
            "position": "center",
        }
        prompt = _build_gen_prompt(material, "赛博朋克")

        self.assertIn("粒子爆炸光效", prompt)
        self.assertIn("金色+橙色", prompt)
        self.assertIn("扩散闪烁", prompt)
        self.assertIn("纯黑背景", prompt)

    def test_text_animation_prompt(self):
        from libtv_cli.remix import _build_gen_prompt

        material = {
            "type": "text_animation",
            "style_description": "霓虹描边文字",
            "color_palette": "紫色+粉色渐变",
            "animation": "从右下角弹入",
            "position": "bottom-right",
        }
        prompt = _build_gen_prompt(material, "炫酷")

        self.assertIn("霓虹描边文字", prompt)
        self.assertIn("纯黑背景", prompt)
        self.assertIn("从右下角弹入", prompt)

    def test_unknown_type_fallback(self):
        from libtv_cli.remix import _build_gen_prompt

        material = {
            "type": "unknown_xyz",
            "style_description": "某种神秘效果",
            "color_palette": "彩虹色",
            "animation": "旋转",
            "position": "fullscreen",
        }
        prompt = _build_gen_prompt(material, "混搭")
        self.assertIn("某种神秘效果", prompt)
        self.assertIn("彩虹色", prompt)


class TestSanitizeName(unittest.TestCase):
    """测试名称清理"""

    def test_basic(self):
        from libtv_cli.remix import _sanitize_name
        self.assertIn("特效", _sanitize_name("发光 特效!"))

    def test_unnamed(self):
        from libtv_cli.remix import _sanitize_name
        self.assertEqual(_sanitize_name("!@#$%"), "_____")


class TestRemix(unittest.TestCase):
    """测试主流程"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)

    @patch("libtv_cli.remix.download_files")
    @patch("libtv_cli.remix.generate_image")
    @patch("libtv_cli.remix.analyze_video")
    def test_full_remix_flow(self, mock_analyze, mock_gen, mock_dl):
        from libtv_cli.remix import remix

        # Mock 视频分析
        mock_analyze.return_value = {
            "materials": [
                {
                    "type": "effect",
                    "name": "发光特效",
                    "style_description": "霓虹光效",
                    "position": "center",
                    "animation": "闪烁",
                    "color_palette": "紫色+蓝色",
                    "count_suggestion": 2,
                },
                {
                    "type": "text_animation",
                    "name": "标题文字",
                    "style_description": "金色描边",
                    "position": "bottom",
                    "animation": "弹入",
                    "color_palette": "金色",
                    "count_suggestion": 1,
                },
            ],
            "overall_style": "赛博朋克风",
        }

        # Mock 图片生成
        mock_gen.return_value = {
            "images": [{"url": "https://example.com/gen.png"}]
        }

        # Mock 下载
        mock_dl.return_value = {
            "downloaded": ["/tmp/out/name_01.png"],
            "total": 1,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            result = remix(
                "/fake/video.mp4",
                output_dir=tmpdir,
                image_model="qwen-image-max",
            )

            self.assertEqual(result["materials_count"], 2)
            self.assertEqual(result["generated_total"], 2)
            self.assertIn("effect/", str(result["library"]))
            self.assertIn("text_animation/", str(result["library"]))

    @patch("libtv_cli.remix.analyze_video")
    def test_remix_no_materials(self, mock_analyze):
        from libtv_cli.remix import remix

        mock_analyze.return_value = {
            "materials": [],
            "overall_style": "",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            result = remix("/fake/video.mp4", output_dir=tmpdir)
            self.assertEqual(result["materials_count"], 0)
            self.assertEqual(result["generated_total"], 0)

    def test_skip_analysis_with_json(self):
        from libtv_cli.remix import remix
        import json

        analysis = {
            "materials": [
                {
                    "type": "sticker",
                    "name": "边框",
                    "style_description": "金色边框",
                    "position": "fullscreen",
                    "animation": "静态",
                    "color_palette": "金色",
                    "count_suggestion": 1,
                }
            ],
            "overall_style": "奢华风",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "analysis.json")
            with open(json_path, "w") as f:
                json.dump(analysis, f)

            with patch("libtv_cli.remix.download_files") as mock_dl, \
                 patch("libtv_cli.remix.generate_image") as mock_gen:

                mock_gen.return_value = {
                    "images": [{"url": "https://example.com/img.png"}]
                }
                mock_dl.return_value = {
                    "downloaded": ["/tmp/out/x_01.png"],
                    "total": 1,
                }

                result = remix(
                    "/fake/video.mp4",
                    output_dir=tmpdir,
                    skip_analysis=True,
                    analysis_json=json_path,
                )

                self.assertEqual(result["materials_count"], 1)
                self.assertEqual(result["generated_total"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
