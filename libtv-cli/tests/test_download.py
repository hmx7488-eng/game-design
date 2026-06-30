"""测试 download.py — 批量下载"""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestDownloadFiles(unittest.TestCase):
    """测试下载逻辑"""

    @patch("libtv_cli.download._download_single")
    def test_basic_download(self, mock_dl):
        from libtv_cli.download import download_files

        mock_dl.side_effect = [
            ("/tmp/out/01.png", None),
            ("/tmp/out/02.png", None),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            result = download_files(
                ["https://a.com/1.png", "https://a.com/2.png"],
                output_dir=tmpdir,
            )
            self.assertEqual(result["total"], 2)
            self.assertEqual(len(result["downloaded"]), 2)
            self.assertEqual(result["output_dir"], tmpdir)

    @patch("libtv_cli.download._download_single")
    def test_download_with_prefix(self, mock_dl):
        from libtv_cli.download import download_files

        mock_dl.side_effect = [
            ("/tmp/out/storyboard_01.png", None),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            result = download_files(
                ["https://a.com/1.png"],
                output_dir=tmpdir,
                prefix="storyboard",
            )
            self.assertEqual(result["total"], 1)

    def test_empty_urls(self):
        from libtv_cli.download import download_files

        result = download_files([])
        self.assertEqual(result["total"], 0)
        self.assertIn("error", result)

    @patch("libtv_cli.download._download_single")
    def test_download_with_errors(self, mock_dl):
        from libtv_cli.download import download_files

        mock_dl.side_effect = [
            ("/tmp/out/01.png", None),
            ("/tmp/out/02.png", "Connection timeout"),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            result = download_files(
                ["https://a.com/1.png", "https://a.com/2.png"],
                output_dir=tmpdir,
            )
            self.assertEqual(result["total"], 1)
            self.assertEqual(len(result["errors"]), 1)
            self.assertEqual(result["errors"][0]["error"], "Connection timeout")


if __name__ == "__main__":
    unittest.main(verbosity=2)
