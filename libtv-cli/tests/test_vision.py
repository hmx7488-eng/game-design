"""测试 vision.py — 视频分析 (原生 multimodal API)"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestVideoEncoding(unittest.TestCase):
    """测试视频帧提取"""

    @patch("libtv_cli.vision.os.path.isfile", return_value=True)
    @patch("libtv_cli.vision.cv2.imencode")
    @patch("libtv_cli.vision.cv2.VideoCapture")
    def test_extract_frames(self, mock_cap_class, mock_imencode, mock_isfile):
        from libtv_cli.vision import _extract_frames
        import numpy as np

        # Mock 一个有 30 帧的视频
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.get.side_effect = lambda prop: {
            cv2.CAP_PROP_FRAME_COUNT: 30,
            cv2.CAP_PROP_FPS: 30.0,
        }.get(prop, 0)
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        mock_cap.read.return_value = (True, frame)
        mock_cap_class.return_value = mock_cap

        # Mock imencode 返回假 JPEG 数据（numpy array，因为代码调用 .tobytes()）
        mock_imencode.return_value = (True, np.array([255, 216, 255], dtype=np.uint8))

        frames = _extract_frames("/fake/video.mp4")
        self.assertIsInstance(frames, list)
        self.assertGreater(len(frames), 0)
        for f in frames:
            self.assertIn("data:image/jpeg;base64,", f)

    @patch("libtv_cli.vision.sys.exit")
    def test_extract_nonexistent(self, mock_exit):
        from libtv_cli.vision import _extract_frames
        # sys.exit 被 mock 后函数不会真正退出，继续执行会触发
        # ZeroDivisionError（空帧列表）。我们只关心 sys.exit(1) 是否被调用。
        try:
            _extract_frames("/nonexistent/video.mp4")
        except (ZeroDivisionError, AttributeError):
            pass
        mock_exit.assert_called()

    @patch("libtv_cli.vision.os.path.isfile", return_value=True)
    @patch("libtv_cli.vision.cv2.VideoCapture")
    @patch("libtv_cli.vision.sys.exit")
    def test_extract_cannot_open(self, mock_exit, mock_cap_class, mock_isfile):
        from libtv_cli.vision import _extract_frames
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = False
        # 即使打不开，后续代码也可能访问 get()/read()，设好默认值
        mock_cap.get.return_value = 0
        mock_cap.read.return_value = (False, None)
        mock_cap_class.return_value = mock_cap

        try:
            _extract_frames("/corrupt/video.mp4")
        except (ZeroDivisionError, AttributeError):
            pass
        mock_exit.assert_called()


# 需要用到的 cv2 常量（避免 import cv2 在无头环境失败）
try:
    import cv2
    _CAP_PROP_FRAME_COUNT = cv2.CAP_PROP_FRAME_COUNT
    _CAP_PROP_FPS = cv2.CAP_PROP_FPS
except ImportError:
    _CAP_PROP_FRAME_COUNT = 7
    _CAP_PROP_FPS = 5


class TestAnalyzeVideo(unittest.TestCase):
    """测试视频分析"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"
        os.environ["DASHSCOPE_BASE_URL"] = "https://dashscope.aliyuncs.com"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)
        os.environ.pop("DASHSCOPE_BASE_URL", None)

    @patch("libtv_cli.vision.post")
    @patch("libtv_cli.vision._extract_frames")
    def test_analyze_success(self, mock_extract, mock_post):
        from libtv_cli.vision import analyze_video

        mock_extract.return_value = ["data:image/jpeg;base64,ZmFrZQ=="]
        mock_post.return_value = {
            "output": {
                "choices": [{
                    "message": {
                        "content": [
                            {"text": '{"materials":[{"type":"effect","name":"发光特效","style_description":"霓虹光效","position":"center","animation":"闪烁","color_palette":"紫+蓝","count_suggestion":5}],"overall_style":"赛博朋克"}'}
                        ]
                    }
                }]
            }
        }

        result = analyze_video("/fake/video.mp4")
        self.assertEqual(len(result["materials"]), 1)
        self.assertEqual(result["materials"][0]["type"], "effect")

        # verify API call
        body = mock_post.call_args[0][1]
        self.assertEqual(body["model"], "qwen-vl-max")
        msgs = body["input"]["messages"]
        self.assertEqual(msgs[0]["role"], "system")
        self.assertEqual(msgs[1]["role"], "user")
        # user content: image + text
        self.assertEqual(msgs[1]["content"][0]["image"], "data:image/jpeg;base64,ZmFrZQ==")
        self.assertEqual(msgs[1]["content"][1]["text"], unittest.mock.ANY)

    @patch("libtv_cli.vision.post")
    @patch("libtv_cli.vision._extract_frames")
    def test_analyze_handles_markdown_json(self, mock_extract, mock_post):
        from libtv_cli.vision import analyze_video

        mock_extract.return_value = ["data:image/jpeg;base64,ZmFrZQ=="]
        mock_post.return_value = {
            "output": {
                "choices": [{
                    "message": {
                        "content": [
                            {"text": '```json\n{"materials":[],"overall_style":"简约"}\n```'}
                        ]
                    }
                }]
            }
        }

        result = analyze_video("/fake/video.mp4")
        self.assertEqual(len(result["materials"]), 0)
        self.assertEqual(result["overall_style"], "简约")

    @patch("libtv_cli.vision.post")
    @patch("libtv_cli.vision._extract_frames")
    def test_analyze_invalid_json(self, mock_extract, mock_post):
        from libtv_cli.vision import analyze_video

        mock_extract.return_value = ["data:image/jpeg;base64,ZmFrZQ=="]
        mock_post.return_value = {
            "output": {
                "choices": [{
                    "message": {
                        "content": [{"text": "I see some effects in this video..."}]
                    }
                }]
            }
        }

        result = analyze_video("/fake/video.mp4")
        self.assertIn("raw_response", result)

    @patch("libtv_cli.vision.post")
    @patch("libtv_cli.vision._extract_frames")
    def test_analyze_empty_choices(self, mock_extract, mock_post):
        from libtv_cli.vision import analyze_video

        mock_extract.return_value = ["data:image/jpeg;base64,ZmFrZQ=="]
        mock_post.return_value = {"output": {"choices": []}}

        result = analyze_video("/fake/video.mp4")
        self.assertEqual(len(result["materials"]), 0)


class TestAnalyzeVideoFromUrl(unittest.TestCase):
    """测试通过 URL 分析"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"
        os.environ["DASHSCOPE_BASE_URL"] = "https://dashscope.aliyuncs.com"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)
        os.environ.pop("DASHSCOPE_BASE_URL", None)

    @patch("libtv_cli.vision.post")
    def test_analyze_url(self, mock_post):
        from libtv_cli.vision import analyze_video_from_url

        mock_post.return_value = {
            "output": {
                "choices": [{
                    "message": {
                        "content": [
                            {"text": '{"materials":[{"type":"transition","name":"闪白转场","style_description":"快速闪白","position":"fullscreen","animation":"0.3秒闪白","color_palette":"白色","count_suggestion":3}],"overall_style":"快节奏"}'}
                        ]
                    }
                }]
            }
        }

        result = analyze_video_from_url("https://example.com/video.mp4")
        self.assertEqual(len(result["materials"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
