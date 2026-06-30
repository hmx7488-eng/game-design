"""
LibTV CLI 单元测试

运行方式:
    cd libtv-cli
    python -m pytest tests/ -v

    或直接运行:
    python tests/test_client.py
"""

import json
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# 确保不触发 access_key 检查
os.environ.setdefault("LIBTV_ACCESS_KEY", "test-key-for-unit-tests")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from libtv_cli.client import build_project_url
from libtv_cli.download import extract_urls_from_messages


class TestBuildProjectUrl(unittest.TestCase):
    """测试项目 URL 构建"""

    def test_valid_project_id(self):
        url = build_project_url("aa3ba04c5044477cb7a00a9e5bf3b4d0")
        self.assertEqual(
            url,
            "https://www.liblib.tv/canvas?projectId=aa3ba04c5044477cb7a00a9e5bf3b4d0",
        )

    def test_empty_project_id(self):
        self.assertEqual(build_project_url(""), "")

    def test_whitespace_project_id(self):
        url = build_project_url("  abc123  ")
        self.assertEqual(url, "https://www.liblib.tv/canvas?projectId=abc123")


class TestExtractUrls(unittest.TestCase):
    """测试 URL 提取逻辑"""

    def test_empty_messages(self):
        urls = extract_urls_from_messages([])
        self.assertEqual(urls, [])

    def test_assistant_text_urls(self):
        messages = [
            {
                "role": "assistant",
                "content": "生成完成！图片: https://libtv-res.liblib.art/claw/abc/001.png 和 https://libtv-res.liblib.art/claw/abc/002.jpg",
            }
        ]
        urls = extract_urls_from_messages(messages)
        self.assertEqual(len(urls), 2)
        self.assertIn("https://libtv-res.liblib.art/claw/abc/001.png", urls)
        self.assertIn("https://libtv-res.liblib.art/claw/abc/002.jpg", urls)

    def test_tool_task_result_images(self):
        messages = [
            {
                "role": "tool",
                "content": json.dumps({
                    "task_result": {
                        "images": [
                            {"previewPath": "https://libtv-res.liblib.art/claw/abc/img1.png"},
                            {"previewPath": "https://libtv-res.liblib.art/claw/abc/img2.png"},
                        ]
                    }
                }),
            }
        ]
        urls = extract_urls_from_messages(messages)
        self.assertEqual(len(urls), 2)

    def test_tool_task_result_videos(self):
        messages = [
            {
                "role": "tool",
                "content": json.dumps({
                    "task_result": {
                        "videos": [
                            {"previewPath": "https://libtv-res.liblib.art/claw/abc/vid1.mp4"},
                            {"url": "https://libtv-res.liblib.art/claw/abc/vid2.mp4"},
                        ]
                    }
                }),
            }
        ]
        urls = extract_urls_from_messages(messages)
        self.assertEqual(len(urls), 2)

    def test_deduplication(self):
        """相同 URL 应该去重"""
        messages = [
            {
                "role": "assistant",
                "content": "https://libtv-res.liblib.art/claw/abc/img.png https://libtv-res.liblib.art/claw/abc/img.png",
            }
        ]
        urls = extract_urls_from_messages(messages)
        self.assertEqual(len(urls), 1)

    def test_non_string_content_skipped(self):
        """非字符串 content 应被跳过"""
        messages = [
            {"role": "assistant", "content": None},
            {"role": "assistant", "content": 123},
        ]
        urls = extract_urls_from_messages(messages)
        self.assertEqual(urls, [])

    def test_invalid_json_tool_content(self):
        """格式错误的 JSON 应被优雅跳过"""
        messages = [
            {"role": "tool", "content": "not valid json!!!"},
        ]
        # 不应抛异常
        urls = extract_urls_from_messages(messages)
        self.assertEqual(urls, [])

    def test_video_urls_in_assistant(self):
        """assistant 消息中的视频 URL"""
        messages = [
            {
                "role": "assistant",
                "content": "视频生成了: https://libtv-res.liblib.art/claw/abc/output.mp4 和 https://libtv-res.liblib.art/claw/abc/output.mov",
            }
        ]
        urls = extract_urls_from_messages(messages)
        self.assertEqual(len(urls), 2)

    def test_webm_urls(self):
        messages = [
            {
                "role": "assistant",
                "content": "https://libtv-res.liblib.art/claw/abc/output.webm",
            }
        ]
        urls = extract_urls_from_messages(messages)
        self.assertEqual(len(urls), 1)


class TestClientApi(unittest.TestCase):
    """测试 API 客户端（mock HTTP）"""

    @patch("libtv_cli.client.urllib.request.urlopen")
    def test_create_session(self, mock_urlopen):
        from libtv_cli.client import create_session

        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "data": {
                "projectUuid": "test-project-uuid",
                "sessionId": "test-session-id",
            }
        }).encode()
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        result = create_session(message="生一个动漫视频")
        self.assertEqual(result["projectUuid"], "test-project-uuid")
        self.assertEqual(result["sessionId"], "test-session-id")

    @patch("libtv_cli.client.urllib.request.urlopen")
    def test_query_session(self, mock_urlopen):
        from libtv_cli.client import query_session

        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "data": {
                "messages": [
                    {"id": "msg-1", "role": "user", "content": "hello"},
                    {"id": "msg-2", "role": "assistant", "content": "完成"},
                ]
            }
        }).encode()
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        result = query_session("test-session-id", after_seq=5)
        self.assertEqual(len(result["messages"]), 2)
        self.assertEqual(result["messages"][0]["role"], "user")

    @patch("libtv_cli.client.urllib.request.urlopen")
    def test_change_project(self, mock_urlopen):
        from libtv_cli.client import change_project

        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({
            "data": {"projectUuid": "new-project-uuid"}
        }).encode()
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        result = change_project()
        self.assertEqual(result["projectUuid"], "new-project-uuid")


if __name__ == "__main__":
    unittest.main(verbosity=2)
