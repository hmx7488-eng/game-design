"""测试 images.py — 图片生成 (原生 multimodal API)"""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestGenerateImage(unittest.TestCase):
    """测试生图"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"
        os.environ["DASHSCOPE_BASE_URL"] = "https://dashscope.aliyuncs.com"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)
        os.environ.pop("DASHSCOPE_BASE_URL", None)

    @patch("libtv_cli.images.post")
    def test_basic_generation(self, mock_post):
        from libtv_cli.images import generate_image

        mock_post.return_value = {
            "output": {
                "choices": [{
                    "finish_reason": "stop",
                    "message": {
                        "role": "assistant",
                        "content": [{"image": "https://example.com/gen.png"}]
                    }
                }]
            },
            "usage": {"image_count": 1, "width": 1024, "height": 1024},
        }

        result = generate_image("a cat", model="qwen-image-max", size="1024*1024")

        self.assertEqual(result["model"], "qwen-image-max")
        self.assertEqual(len(result["images"]), 1)
        self.assertEqual(result["images"][0]["url"], "https://example.com/gen.png")
        self.assertEqual(result["usage"]["image_count"], 1)

    @patch("libtv_cli.images.post")
    def test_generation_with_ref_image(self, mock_post):
        from libtv_cli.images import generate_image

        mock_post.return_value = {
            "output": {
                "choices": [{
                    "message": {
                        "content": [{"image": "https://example.com/edit.png"}]
                    }
                }]
            },
            "usage": {},
        }

        result = generate_image(
            "change to forest background",
            model="qwen-image-edit-max",
            ref_image_url="https://ref.png",
            ref_strength=0.8,
            negative_prompt="blurry",
            seed=42,
            prompt_extend=False,
            watermark=True,
        )

        self.assertEqual(len(result["images"]), 1)

        # verify API call body
        call_args = mock_post.call_args
        path = call_args[0][0]
        body = call_args[0][1]
        self.assertIn("multimodal-generation", path)
        self.assertEqual(body["model"], "qwen-image-edit-max")
        self.assertEqual(body["parameters"]["negative_prompt"], "blurry")
        self.assertEqual(body["parameters"]["seed"], 42)
        self.assertFalse(body["parameters"]["prompt_extend"])
        self.assertTrue(body["parameters"]["watermark"])
        self.assertEqual(body["parameters"]["ref_strength"], 0.8)

        # check content has image ref
        msg_content = body["input"]["messages"][0]["content"]
        self.assertEqual(msg_content[0]["image"], "https://ref.png")
        self.assertEqual(msg_content[1]["text"], "change to forest background")

    @patch("libtv_cli.images.post")
    def test_generation_multiple_images(self, mock_post):
        from libtv_cli.images import generate_image

        mock_post.return_value = {
            "output": {
                "choices": [{
                    "message": {
                        "content": [
                            {"image": "https://example.com/1.png"},
                            {"image": "https://example.com/2.png"},
                            {"image": "https://example.com/3.png"},
                        ]
                    }
                }]
            },
            "usage": {"image_count": 3},
        }

        result = generate_image("cats", model="qwen-image-2.0-pro", n=3)
        self.assertEqual(len(result["images"]), 3)

    @patch("libtv_cli.images.post")
    def test_generation_empty_response(self, mock_post):
        from libtv_cli.images import generate_image

        mock_post.return_value = {
            "output": {"choices": []},
            "usage": {},
        }

        result = generate_image("test")
        self.assertEqual(len(result["images"]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
