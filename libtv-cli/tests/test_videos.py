"""测试 videos.py — 视频生成 + 轮询"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestCreateVideoTask(unittest.TestCase):
    """测试创建视频任务"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)

    @patch("libtv_cli.videos.post")
    def test_create_text_to_video(self, mock_post):
        from libtv_cli.videos import create_video_task

        mock_post.return_value = {
            "output": {
                "task_id": "task-abc-123",
                "task_status": "PENDING",
            }
        }

        result = create_video_task(
            "a cat walking",
            model="wan2.5-t2v-preview",
            size="1280*720",
            duration=5,
        )

        self.assertEqual(result["task_id"], "task-abc-123")
        self.assertEqual(result["status"], "PENDING")

        # verify the API call
        call_args = mock_post.call_args
        self.assertIn("X-DashScope-Async", call_args.kwargs["extra_headers"])
        self.assertEqual(
            call_args.kwargs["extra_headers"]["X-DashScope-Async"],
            "enable",
        )

    @patch("libtv_cli.videos.post")
    def test_create_image_to_video(self, mock_post):
        from libtv_cli.videos import create_video_task

        mock_post.return_value = {
            "output": {"task_id": "task-i2v", "task_status": "PENDING"}
        }

        result = create_video_task(
            "animate this",
            model="wan2.5-i2v-preview",
            ref_image_url="https://example.com/ref.png",
        )

        self.assertEqual(result["task_id"], "task-i2v")

        # verify img_url was passed
        body = mock_post.call_args.kwargs["json_body"]
        self.assertEqual(
            body["input"]["img_url"],
            "https://example.com/ref.png",
        )


class TestPollVideoTask(unittest.TestCase):
    """测试轮询视频任务"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)

    @patch("libtv_cli.videos.get")
    def test_poll_pending(self, mock_get):
        from libtv_cli.videos import poll_video_task

        mock_get.return_value = {
            "output": {"task_id": "task-1", "task_status": "PENDING"}
        }

        result = poll_video_task("task-1")
        self.assertEqual(result["status"], "PENDING")

    @patch("libtv_cli.videos.get")
    def test_poll_succeeded(self, mock_get):
        from libtv_cli.videos import poll_video_task

        mock_get.return_value = {
            "output": {
                "task_id": "task-1",
                "task_status": "SUCCEEDED",
                "video_url": "https://example.com/vid.mp4",
            }
        }

        result = poll_video_task("task-1")
        self.assertEqual(result["status"], "SUCCEEDED")
        self.assertEqual(result["video_url"], "https://example.com/vid.mp4")

    @patch("libtv_cli.videos.get")
    def test_poll_failed(self, mock_get):
        from libtv_cli.videos import poll_video_task

        mock_get.return_value = {
            "output": {
                "task_id": "task-1",
                "task_status": "FAILED",
                "message": "content policy violation",
            }
        }

        result = poll_video_task("task-1")
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["error"], "content policy violation")


class TestWaitForVideo(unittest.TestCase):
    """测试等待视频完成"""

    def setUp(self):
        os.environ["DASHSCOPE_API_KEY"] = "sk-test"

    def tearDown(self):
        os.environ.pop("DASHSCOPE_API_KEY", None)

    @patch("libtv_cli.videos.poll_video_task")
    def test_wait_success(self, mock_poll):
        from libtv_cli.videos import wait_for_video

        mock_poll.side_effect = [
            {"task_id": "t1", "status": "PENDING"},
            {"task_id": "t1", "status": "RUNNING"},
            {
                "task_id": "t1",
                "status": "SUCCEEDED",
                "video_url": "https://example.com/v.mp4",
            },
        ]

        result = wait_for_video("t1", poll_interval=0.01, timeout=30)
        self.assertEqual(result["status"], "SUCCEEDED")
        self.assertEqual(result["video_url"], "https://example.com/v.mp4")
        self.assertEqual(mock_poll.call_count, 3)

    @patch("libtv_cli.videos.poll_video_task")
    def test_wait_timeout(self, mock_poll):
        from libtv_cli.videos import wait_for_video

        mock_poll.return_value = {"task_id": "t1", "status": "PENDING"}

        result = wait_for_video("t1", poll_interval=0.01, timeout=0.02)
        self.assertEqual(result["status"], "TIMEOUT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
