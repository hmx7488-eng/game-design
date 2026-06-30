"""测试 files.py — 文件上传"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestUploadFile(unittest.TestCase):
    """测试文件上传"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)

    @patch("libtv_cli.files.post_multipart")
    def test_upload_image(self, mock_post):
        from libtv_cli.files import upload_file

        mock_post.return_value = {
            "id": "file-abc",
            "filename": "test.png",
            "bytes": 1024,
            "created_at": 1710000000,
            "object": "file",
        }

        # 需要真实存在的文件
        test_path = os.path.join(os.path.dirname(__file__), "__init__.py")
        if not os.path.exists(test_path):
            # 创建一个临时文件
            test_path = os.path.join(os.path.dirname(__file__), "test_upload_temp.png")
            with open(test_path, "w") as f:
                f.write("fake png data")

        try:
            result = upload_file(test_path)
            self.assertEqual(result["id"], "file-abc")
            self.assertEqual(result["filename"], "test.png")
        finally:
            if "test_upload_temp" in test_path and os.path.exists(test_path):
                os.remove(test_path)

    @patch("builtins.open")
    @patch("libtv_cli.files.post_multipart")
    @patch("libtv_cli.files.sys.exit")
    @patch("libtv_cli.files.os.path.getsize", return_value=1024)
    @patch("libtv_cli.files.os.path.isfile", return_value=False)
    def test_upload_nonexistent_file(self, mock_isfile, mock_size, mock_exit, mock_post, mock_open):
        from libtv_cli.files import upload_file

        upload_file("/nonexistent/path/file.png")
        mock_exit.assert_called_once_with(1)

    @patch("builtins.open")
    @patch("libtv_cli.files.post_multipart")
    @patch("libtv_cli.files.sys.exit")
    @patch("libtv_cli.files.os.path.isfile", return_value=True)
    @patch("libtv_cli.files.os.path.getsize", return_value=1024)
    def test_upload_wrong_type(self, mock_size, mock_isfile, mock_exit, mock_post, mock_open):
        from libtv_cli.files import upload_file

        with patch("libtv_cli.files.mimetypes.guess_type", return_value=("text/plain", None)):
            upload_file("/fake/test.txt")
            mock_exit.assert_called_once_with(1)

    @patch("libtv_cli.files.post_multipart")
    @patch("libtv_cli.files.sys.exit")
    def test_upload_oversized_file(self, mock_exit, mock_post):
        from libtv_cli.files import upload_file, MAX_FILE_SIZE

        with patch("libtv_cli.files.os.path.getsize", return_value=MAX_FILE_SIZE + 1):
            with patch("libtv_cli.files.os.path.isfile", return_value=True):
                with patch("libtv_cli.files.mimetypes.guess_type", return_value=("image/png", None)):
                    with patch("builtins.open", MagicMock()):
                        upload_file("/fake/large.png")
                        mock_exit.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
