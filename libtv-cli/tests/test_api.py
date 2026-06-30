"""测试 api.py — 鉴权、URL、HTTP 封装"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestApiAuth(unittest.TestCase):
    """测试鉴权"""

    def test_get_api_key_set(self):
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "sk-test-123"}):
            from libtv_cli.api import get_api_key
            self.assertEqual(get_api_key(), "sk-test-123")

    @patch("libtv_cli.api.sys.exit")
    def test_get_api_key_missing(self, mock_exit):
        with patch.dict(os.environ, {}, clear=True):
            from libtv_cli.api import get_api_key
            get_api_key()
            mock_exit.assert_called_once_with(1)


class TestApiBaseUrl(unittest.TestCase):
    """测试 base URL"""

    def test_default_base_url(self):
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "sk-test"}, clear=True):
            from libtv_cli.api import get_base_url
            self.assertEqual(
                get_base_url(),
                "https://dashscope-intl.aliyuncs.com",
            )

    def test_custom_base_url(self):
        with patch.dict(os.environ, {
            "DASHSCOPE_API_KEY": "sk-test",
            "DASHSCOPE_BASE_URL": "https://dashscope.aliyuncs.com",
        }, clear=True):
            from libtv_cli.api import get_base_url
            self.assertEqual(
                get_base_url(),
                "https://dashscope.aliyuncs.com",
            )

    def test_compat_base_url(self):
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "sk-test"}, clear=True):
            from libtv_cli.api import get_compat_base_url
            self.assertEqual(
                get_compat_base_url(),
                "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
            )


class TestApiHttp(unittest.TestCase):
    """测试 HTTP 方法"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"

    def tearDown(self):
        if "DASHSCOPE_API_KEY" in os.environ:
            del os.environ["DASHSCOPE_API_KEY"]

    @patch("libtv_cli.api.requests.post")
    def test_post_success(self, mock_post):
        from libtv_cli.api import post
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.json.return_value = {"data": "ok"}
        mock_post.return_value = mock_resp

        result = post("/api/v1/test", {"key": "val"})
        self.assertEqual(result, {"data": "ok"})
        mock_post.assert_called_once()

    @patch("libtv_cli.api.requests.get")
    def test_get_success(self, mock_get):
        from libtv_cli.api import get
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.json.return_value = {"data": "ok"}
        mock_get.return_value = mock_resp

        result = get("/api/v1/test")
        self.assertEqual(result, {"data": "ok"})

    @patch("libtv_cli.api.requests.post")
    @patch("libtv_cli.api.sys.exit")
    def test_post_http_error(self, mock_exit, mock_post):
        from libtv_cli.api import post
        mock_resp = MagicMock()
        mock_resp.ok = False
        mock_resp.status_code = 401
        mock_resp.text = "Unauthorized"
        mock_post.return_value = mock_resp

        post("/api/v1/test", {})
        mock_exit.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
