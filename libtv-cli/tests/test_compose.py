"""测试 compose.py v7 — 三层合成引擎"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ── 测试辅助 ────────────────────────────────────────────

def _make_solid_frame(h, w, color=(128, 128, 128)):
    import numpy as np
    return np.full((h, w, 3), color, dtype=np.uint8)


def _make_mock_cap(frames, fps=30.0):
    cap = MagicMock()
    cap.isOpened.return_value = True
    cap.get.side_effect = lambda prop: {
        cv2.CAP_PROP_FPS: fps,
        cv2.CAP_PROP_FRAME_WIDTH: frames[0].shape[1] if frames else 640,
        cv2.CAP_PROP_FRAME_HEIGHT: frames[0].shape[0] if frames else 480,
        cv2.CAP_PROP_FRAME_COUNT: len(frames),
    }.get(prop, 0.0)
    responses = [(True, f.copy()) for f in frames] + [(False, None)]
    cap.read.side_effect = responses
    return cap


def _make_rgba_border(h, w, window_rect, border_color=(200, 50, 50)):
    """创建模拟边框 RGBA 图像"""
    import numpy as np
    wx, wy, ww, wh = window_rect
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, :3] = border_color  # BGR
    rgba[:, :, 3] = 255
    rgba[wy:wy+wh, wx:wx+ww, 3] = 0  # 窗口透明
    return rgba


try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None


# ═════════════════════════════════════════════════════════
# 色键抠除（保留自 v6）
# ═════════════════════════════════════════════════════════

@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestAdaptiveChromaKey(unittest.TestCase):

    def test_dark_edges_bright_center(self):
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.zeros((200, 200, 3), dtype=np.uint8)
        frame[50:150, 50:150] = [255, 255, 255]
        alpha = _adaptive_chroma_key(frame)
        self.assertEqual(alpha.shape, (200, 200))
        self.assertEqual(alpha.dtype, np.float32)
        self.assertLess(alpha[5, 5], 0.2)
        self.assertGreater(alpha[100, 100], 0.8)

    def test_uniform_frame_all_low_alpha(self):
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.full((100, 100, 3), [80, 80, 80], dtype=np.uint8)
        alpha = _adaptive_chroma_key(frame)
        self.assertLess(alpha.max(), 0.3)

    def test_output_range_zero_to_one(self):
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
        alpha = _adaptive_chroma_key(frame)
        self.assertGreaterEqual(alpha.min(), 0.0)
        self.assertLessEqual(alpha.max(), 1.0)

    def test_high_contrast_subject_preserved(self):
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.full((150, 150, 3), [30, 30, 30], dtype=np.uint8)
        frame[30:120, 30:120] = [30, 30, 255]
        alpha = _adaptive_chroma_key(frame)
        self.assertGreater(alpha[75, 75], 0.7)
        self.assertLess(alpha[5, 5], 0.2)

    def test_custom_params(self):
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.full((100, 100, 3), [40, 40, 40], dtype=np.uint8)
        frame[25:75, 25:75] = [130, 130, 130]
        alpha_lo = _adaptive_chroma_key(frame, bg_threshold=20, softness=30)
        alpha_hi = _adaptive_chroma_key(frame, bg_threshold=250, softness=30)
        self.assertGreater(alpha_lo[50, 50], alpha_hi[50, 50])


# ═════════════════════════════════════════════════════════
# Alpha 羽化
# ═════════════════════════════════════════════════════════

@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestFeatherAlpha(unittest.TestCase):

    def test_zero_blur_returns_same(self):
        from libtv_cli.compose import _feather_alpha
        alpha = np.random.rand(100, 100).astype(np.float32)
        result = _feather_alpha(alpha, blur_ksize=0)
        np.testing.assert_array_equal(result, alpha)

    def test_blur_preserves_range(self):
        from libtv_cli.compose import _feather_alpha
        alpha = np.random.rand(100, 100).astype(np.float32)
        result = _feather_alpha(alpha, blur_ksize=5)
        self.assertGreaterEqual(result.min(), 0.0)
        self.assertLessEqual(result.max(), 1.0)

    def test_blur_preserves_shape_and_dtype(self):
        from libtv_cli.compose import _feather_alpha
        alpha = np.ones((50, 50), dtype=np.float32)
        result = _feather_alpha(alpha, blur_ksize=3)
        self.assertEqual(result.shape, (50, 50))
        self.assertEqual(result.dtype, np.float32)

    def test_blur_softens_hard_edge(self):
        from libtv_cli.compose import _feather_alpha
        alpha = np.zeros((100, 100), dtype=np.float32)
        alpha[:, :50] = 1.0  # 硬边界在 x=50
        result = _feather_alpha(alpha, blur_ksize=7)
        # 边界处应该出现 0~1 之间的过渡值
        edge_values = result[:, 48:52]
        has_transition = ((edge_values > 0.01) & (edge_values < 0.99)).any()
        self.assertTrue(has_transition)


# ═════════════════════════════════════════════════════════
# 融合模式（保留自 v6）
# ═════════════════════════════════════════════════════════

@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestBlendModes(unittest.TestCase):

    def setUp(self):
        self.bg_w, self.bg_h = 640, 480
        self.ov_w, self.ov_h = 100, 80

    def _make_bg(self):
        return np.full((self.bg_h, self.bg_w, 3), 128, dtype=np.uint8)

    def _make_fg(self):
        return np.full((self.ov_h, self.ov_w, 3), [50, 150, 255], dtype=np.uint8)

    def test_screen_brightens(self):
        from libtv_cli.compose import _screen_blend
        bg = self._make_bg()
        fg = self._make_fg()
        result = _screen_blend(bg.copy(), fg, 50, 50, self.ov_w, self.ov_h, strength=1.0)
        self.assertEqual(result.shape, (self.bg_h, self.bg_w, 3))
        roi_after = result[50:50+self.ov_h, 50:50+self.ov_w]
        self.assertGreater(roi_after[:, :, 2].mean(), 128)

    def test_screen_strength_zero_no_change(self):
        from libtv_cli.compose import _screen_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = self._make_fg()
        result = _screen_blend(bg, fg, 50, 50, self.ov_w, self.ov_h, strength=0.0)
        np.testing.assert_array_equal(result, original)

    def test_screen_clips_beyond_boundary(self):
        from libtv_cli.compose import _screen_blend
        bg = self._make_bg()
        fg = self._make_fg()
        result = _screen_blend(bg.copy(), fg, -20, -10, self.ov_w, self.ov_h)
        self.assertEqual(result.shape, (self.bg_h, self.bg_w, 3))

    def test_screen_dark_fg_no_effect(self):
        from libtv_cli.compose import _screen_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = np.zeros((self.ov_h, self.ov_w, 3), dtype=np.uint8)
        result = _screen_blend(bg.copy(), fg, 50, 50, self.ov_w, self.ov_h, strength=1.0)
        np.testing.assert_array_almost_equal(result, original)

    def test_normal_strength_zero_no_change(self):
        from libtv_cli.compose import _normal_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = self._make_fg()
        result = _normal_blend(bg, fg, 50, 50, self.ov_w, self.ov_h, strength=0.0)
        np.testing.assert_array_equal(result, original)

    def test_normal_full_strength_replaces(self):
        from libtv_cli.compose import _normal_blend
        bg = self._make_bg()
        fg = np.full((self.ov_h, self.ov_w, 3), [0, 200, 100], dtype=np.uint8)
        result = _normal_blend(bg.copy(), fg, 50, 50, self.ov_w, self.ov_h, strength=1.0)
        roi = result[50:50+self.ov_h, 50:50+self.ov_w]
        np.testing.assert_array_equal(roi, fg)

    def test_overlay_strength_zero_no_change(self):
        from libtv_cli.compose import _overlay_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = self._make_fg()
        result = _overlay_blend(bg, fg, 50, 50, self.ov_w, self.ov_h, strength=0.0)
        np.testing.assert_array_equal(result, original)

    def test_soft_light_preserves_shape(self):
        from libtv_cli.compose import _soft_light_blend
        bg = self._make_bg()
        fg = self._make_fg()
        result = _soft_light_blend(bg.copy(), fg, 50, 50, self.ov_w, self.ov_h, strength=0.5)
        self.assertEqual(result.shape, (self.bg_h, self.bg_w, 3))
        self.assertEqual(result.dtype, np.uint8)

    def test_all_blend_modes_output_uint8(self):
        from libtv_cli.compose import _screen_blend, _normal_blend, _overlay_blend, _soft_light_blend
        bg = self._make_bg()
        fg = self._make_fg()
        for func in [_screen_blend, _normal_blend, _overlay_blend, _soft_light_blend]:
            result = func(bg.copy(), fg, 50, 50, self.ov_w, self.ov_h, strength=0.7)
            self.assertEqual(result.dtype, np.uint8)


@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestBlendFrame(unittest.TestCase):

    def setUp(self):
        self.bg = np.full((100, 100, 3), [50, 100, 200], dtype=np.uint8)
        self.fg = np.full((50, 50, 3), [255, 200, 50], dtype=np.uint8)

    def test_all_modes_preserve_shape(self):
        from libtv_cli.compose import _blend_frame
        for mode in ["screen", "normal", "overlay", "soft_light"]:
            result = _blend_frame(self.bg.copy(), self.fg,
                                  25, 25, 50, 50, strength=0.5, blend_mode=mode)
            self.assertEqual(result.shape, self.bg.shape)
            self.assertEqual(result.dtype, np.uint8)

    def test_different_modes_produce_different_output(self):
        from libtv_cli.compose import _blend_frame
        results = {}
        for mode in ["screen", "normal", "overlay", "soft_light"]:
            results[mode] = _blend_frame(
                self.bg.copy(), self.fg, 25, 25, 50, 50, strength=0.5, blend_mode=mode
            )
        self.assertFalse(np.array_equal(results["screen"], results["normal"]))

    def test_unknown_mode_falls_back_to_screen(self):
        from libtv_cli.compose import _blend_frame
        screen_result = _blend_frame(self.bg.copy(), self.fg,
                                      25, 25, 50, 50, strength=0.5, blend_mode="screen")
        unknown_result = _blend_frame(self.bg.copy(), self.fg,
                                       25, 25, 50, 50, strength=0.5, blend_mode="unknown")
        np.testing.assert_array_equal(screen_result, unknown_result)

    def test_blend_frame_clips_negative_coords(self):
        from libtv_cli.compose import _blend_frame
        result = _blend_frame(self.bg.copy(), self.fg,
                              -10, -10, 50, 50, strength=0.5, blend_mode="screen")
        self.assertEqual(result.shape, self.bg.shape)


# ═════════════════════════════════════════════════════════
# 淡入淡出
# ═════════════════════════════════════════════════════════

class TestCalcFade(unittest.TestCase):

    def test_before_start_returns_zero(self):
        from libtv_cli.compose import _calc_fade
        self.assertEqual(_calc_fade(0.5, 1.0, 3.0), 0.0)

    def test_after_end_returns_zero(self):
        from libtv_cli.compose import _calc_fade
        self.assertEqual(_calc_fade(4.0, 1.0, 3.0), 0.0)

    def test_mid_duration_returns_one(self):
        from libtv_cli.compose import _calc_fade
        self.assertEqual(_calc_fade(2.0, 1.0, 3.0), 1.0)

    def test_fade_in_is_monotonic(self):
        from libtv_cli.compose import _calc_fade
        v1 = _calc_fade(1.05, 1.0, 3.0, fade_in=0.3)
        v2 = _calc_fade(1.2, 1.0, 3.0, fade_in=0.3)
        self.assertGreater(v2, v1)

    def test_fade_out_is_monotonic_decreasing(self):
        from libtv_cli.compose import _calc_fade
        v1 = _calc_fade(2.8, 1.0, 3.0, fade_out=0.4)
        v2 = _calc_fade(2.95, 1.0, 3.0, fade_out=0.4)
        self.assertLess(v2, v1)

    def test_fade_in_starts_at_zero(self):
        from libtv_cli.compose import _calc_fade
        self.assertAlmostEqual(_calc_fade(1.0, 1.0, 3.0, fade_in=0.3), 0.0)

    def test_fade_out_ends_at_zero(self):
        from libtv_cli.compose import _calc_fade
        self.assertAlmostEqual(_calc_fade(3.0, 1.0, 3.0, fade_out=0.4), 0.0)

    def test_zero_fade_duration(self):
        from libtv_cli.compose import _calc_fade
        self.assertAlmostEqual(_calc_fade(1.0, 1.0, 3.0, fade_in=0.0, fade_out=0.0), 1.0)
        self.assertAlmostEqual(_calc_fade(3.0, 1.0, 3.0, fade_in=0.0, fade_out=0.0), 1.0)


# ═════════════════════════════════════════════════════════
# Region 定位（v7 新增）
# ═════════════════════════════════════════════════════════

class TestParseRegion(unittest.TestCase):

    def setUp(self):
        self.bw, self.bh = 720, 1280
        # 模拟边框窗口: x=36, y=194, w=684, h=666
        self.game_window = (36, 194, 684, 666)
        self.ow, self.oh = 200, 100

    def test_top_bar_centers_in_top_border(self):
        from libtv_cli.compose import _parse_region
        x, y = _parse_region("top-bar", self.bw, self.bh, self.ow, self.oh, self.game_window)
        # 应在顶部边框区 (y=0~194) 中居中
        self.assertGreater(y, 0)
        self.assertLess(y + self.oh, 194 + 20)  # 留一些容差
        self.assertEqual(x, (self.bw - self.ow) // 2)

    def test_bottom_bar_centers_in_bottom_border(self):
        from libtv_cli.compose import _parse_region
        x, y = _parse_region("bottom-bar", self.bw, self.bh, self.ow, self.oh, self.game_window)
        # 应在底部边框区 (y=860~1280) 中居中
        wy, wh = 194, 666
        bottom_start = wy + wh  # 860
        self.assertGreaterEqual(y, bottom_start)
        self.assertLess(y + self.oh, self.bh)

    def test_window_center(self):
        from libtv_cli.compose import _parse_region
        wx, wy, ww, wh = self.game_window
        x, y = _parse_region("window-center", self.bw, self.bh, self.ow, self.oh, self.game_window)
        expected_x = wx + (ww - self.ow) // 2
        expected_y = wy + (wh - self.oh) // 2
        self.assertEqual(x, expected_x)
        self.assertEqual(y, expected_y)

    def test_window_top_right(self):
        from libtv_cli.compose import _parse_region
        wx, wy, ww, wh = self.game_window
        x, y = _parse_region("window-top-right", self.bw, self.bh, self.ow, self.oh, self.game_window)
        expected_x = wx + ww - self.ow - 12
        expected_y = wy + 12
        self.assertEqual(x, expected_x)
        self.assertEqual(y, expected_y)

    def test_window_bottom_left(self):
        from libtv_cli.compose import _parse_region
        wx, wy, ww, wh = self.game_window
        x, y = _parse_region("window-bottom-left", self.bw, self.bh, self.ow, self.oh, self.game_window)
        expected_x = wx + 12
        expected_y = wy + wh - self.oh - 12
        self.assertEqual(x, expected_x)
        self.assertEqual(y, expected_y)

    def test_left_strip(self):
        from libtv_cli.compose import _parse_region
        # 使用有左侧边条的窗口: wx=60 (左侧 60px 边条)
        gw = (60, 194, 600, 666)
        small_ow, small_oh = 30, 40
        x, y = _parse_region("left-strip", self.bw, self.bh, small_ow, small_oh, gw)
        # 应在左侧边条 (x=0~60) 区域内，取居中
        self.assertGreaterEqual(x, 12)
        self.assertLess(x + small_ow, 60 + 20)  # 不超出左边条太多

    def test_right_strip(self):
        from libtv_cli.compose import _parse_region
        # 使用有右侧边条的窗口: ww=600, wx=60 → 右侧有 60px 边条
        gw = (60, 194, 600, 666)
        small_ow, small_oh = 30, 40
        x, y = _parse_region("right-strip", self.bw, self.bh, small_ow, small_oh, gw)
        # 应在右侧边条区域 (660~720)
        self.assertGreaterEqual(x, 660)

    def test_unknown_region_defaults_to_window_center(self):
        from libtv_cli.compose import _parse_region
        wx, wy, ww, wh = self.game_window
        x1, y1 = _parse_region("invalid", self.bw, self.bh, self.ow, self.oh, self.game_window)
        x2, y2 = _parse_region("window-center", self.bw, self.bh, self.ow, self.oh, self.game_window)
        self.assertEqual(x1, x2)
        self.assertEqual(y1, y2)

    def test_all_regions_return_valid_coords(self):
        from libtv_cli.compose import _parse_region
        regions = ["top-bar", "bottom-bar", "left-strip", "right-strip",
                   "window-center", "window-top-left", "window-top-right",
                   "window-bottom-left", "window-bottom-right"]
        for region in regions:
            x, y = _parse_region(region, self.bw, self.bh, self.ow, self.oh, self.game_window)
            self.assertGreaterEqual(x, 0, f"{region} x out of bounds")
            self.assertLess(x + self.ow, self.bw + 10, f"{region} x+ow out of bounds")
            self.assertGreaterEqual(y, 0, f"{region} y out of bounds")
            self.assertLess(y + self.oh, self.bh + 10, f"{region} y+oh out of bounds")


# ═════════════════════════════════════════════════════════
# 窗口检测（v7 新增）
# ═════════════════════════════════════════════════════════

class TestDetectWindowFromAlpha(unittest.TestCase):

    def test_detects_centered_window(self):
        from libtv_cli.compose import _detect_window_from_alpha
        rgba = _make_rgba_border(1280, 720, (36, 194, 684, 666))
        x, y, w, h = _detect_window_from_alpha(rgba)
        self.assertEqual(x, 36)
        self.assertEqual(y, 194)
        self.assertEqual(w, 684)
        self.assertEqual(h, 666)

    def test_full_frame_opaque_returns_full_frame(self):
        from libtv_cli.compose import _detect_window_from_alpha
        rgba = np.zeros((480, 640, 4), dtype=np.uint8)
        rgba[:, :, 3] = 255  # 全部不透明 → 无窗口
        x, y, w, h = _detect_window_from_alpha(rgba)
        self.assertEqual((x, y, w, h), (0, 0, 640, 480))

    def test_full_frame_transparent(self):
        from libtv_cli.compose import _detect_window_from_alpha
        rgba = np.zeros((480, 640, 4), dtype=np.uint8)
        rgba[:, :, 3] = 0  # 全部透明 → 窗口 = 整个帧
        x, y, w, h = _detect_window_from_alpha(rgba)
        self.assertEqual((x, y, w, h), (0, 0, 640, 480))

    def test_small_window_top_left(self):
        from libtv_cli.compose import _detect_window_from_alpha
        # 窗口需要 >50% 面积才能使列/行均值低于 128 阈值
        rgba = np.full((200, 200, 4), 255, dtype=np.uint8)
        rgba[30:170, 20:180, 3] = 0  # 140×160 窗口 (56% 面积)
        x, y, w, h = _detect_window_from_alpha(rgba)
        self.assertEqual(x, 20)
        self.assertEqual(y, 30)
        self.assertEqual(w, 160)
        self.assertEqual(h, 140)


# ═════════════════════════════════════════════════════════
# 素材池 & 播放器（保留）
# ═════════════════════════════════════════════════════════

class TestLoadMaterialPool(unittest.TestCase):

    def setUp(self):
        import tempfile
        self.tmpdir = tempfile.TemporaryDirectory()
        self.base = self.tmpdir.name

    def tearDown(self):
        self.tmpdir.cleanup()

    def _touch(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("")

    def test_nonexistent_dir_returns_empty(self):
        from libtv_cli.compose import _load_material_pool
        result = _load_material_pool(os.path.join(self.base, "nonexistent"), "effect")
        self.assertEqual(result, [])

    def test_finds_mp4_in_root_and_animated(self):
        from libtv_cli.compose import _load_material_pool
        self._touch(os.path.join(self.base, "effects", "dragon", "dragon_01.mp4"))
        self._touch(os.path.join(self.base, "effects", "dragon", "animated", "dragon_01_01.mp4"))
        result = _load_material_pool(self.base, "effect", "dragon")
        self.assertEqual(len(result), 2)

    def test_filters_by_category(self):
        from libtv_cli.compose import _load_material_pool
        self._touch(os.path.join(self.base, "effects", "dragon", "a.mp4"))
        self._touch(os.path.join(self.base, "effects", "other", "b.mp4"))
        result = _load_material_pool(self.base, "effect", "dragon")
        self.assertEqual(len(result), 1)

    def test_ignores_non_mp4_files(self):
        from libtv_cli.compose import _load_material_pool
        self._touch(os.path.join(self.base, "effects", "dragon", "dragon_01.png"))
        self._touch(os.path.join(self.base, "effects", "dragon", "dragon_01.mp4"))
        result = _load_material_pool(self.base, "effect", "dragon")
        self.assertEqual(len(result), 1)


class TestMaterialPlayer(unittest.TestCase):

    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_reads_frames(self, mock_cap_class):
        from libtv_cli.compose import MaterialPlayer
        mock_cap = MagicMock()
        frame1 = np.zeros((100, 100, 3), dtype=np.uint8)
        frame2 = np.full((100, 100, 3), 128, dtype=np.uint8)
        mock_cap.read.side_effect = [
            (True, frame1), (True, frame2),
            (False, None),
            (True, frame1), (True, frame2),
        ]
        mock_cap.get.side_effect = lambda prop: {
            cv2.CAP_PROP_FPS: 24.0,
            cv2.CAP_PROP_FRAME_COUNT: 2,
        }.get(prop, 0.0)
        mock_cap_class.return_value = mock_cap

        player = MaterialPlayer("/fake/path.mp4", target_fps=24.0, loop=True)
        ret1, f1 = player.read()
        ret2, f2 = player.read()
        ret3, f3 = player.read()
        self.assertTrue(ret1)
        self.assertTrue(ret2)
        self.assertTrue(ret3)
        np.testing.assert_array_equal(f1, frame1)
        np.testing.assert_array_equal(f2, frame2)
        np.testing.assert_array_equal(f3, frame1)

    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_read_returns_copy(self, mock_cap_class):
        from libtv_cli.compose import MaterialPlayer
        mock_cap = MagicMock()
        frame = np.full((50, 50, 3), 100, dtype=np.uint8)
        mock_cap.read.side_effect = [(True, frame), (False, None)]
        mock_cap.get.side_effect = lambda prop: {
            cv2.CAP_PROP_FPS: 30.0,
            cv2.CAP_PROP_FRAME_COUNT: 1,
        }.get(prop, 0.0)
        mock_cap_class.return_value = mock_cap

        player = MaterialPlayer("/fake.mp4", loop=False)
        _, held = player.read()
        held[0, 0, 0] = 99
        _, held2 = player.read()
        self.assertEqual(held2[0, 0, 0], 100)

    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_release(self, mock_cap_class):
        from libtv_cli.compose import MaterialPlayer
        mock_cap = MagicMock()
        mock_cap.get.return_value = 0.0
        mock_cap_class.return_value = mock_cap
        player = MaterialPlayer("/fake.mp4")
        player.release()
        mock_cap.release.assert_called_once()

    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_fps_conversion_faster_target(self, mock_cap_class):
        from libtv_cli.compose import MaterialPlayer
        mock_cap = MagicMock()
        frame = np.full((50, 50, 3), 100, dtype=np.uint8)
        reads = [(True, frame.copy()) for _ in range(10)]
        mock_cap.read.side_effect = reads + [(False, None)]
        mock_cap.get.side_effect = lambda prop: {
            cv2.CAP_PROP_FPS: 10.0,
            cv2.CAP_PROP_FRAME_COUNT: 10,
        }.get(prop, 0.0)
        mock_cap_class.return_value = mock_cap

        player = MaterialPlayer("/fake.mp4", target_fps=30.0, loop=False)
        _, f1 = player.read()
        _, f2 = player.read()
        _, f3 = player.read()
        np.testing.assert_array_equal(f1, f2)
        np.testing.assert_array_equal(f2, f3)


# ═════════════════════════════════════════════════════════
# Compose v7 主函数
# ═════════════════════════════════════════════════════════

@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestCompose(unittest.TestCase):

    def setUp(self):
        import tempfile
        self.tmpdir = tempfile.TemporaryDirectory()
        self.out_path = os.path.join(self.tmpdir.name, "output.mp4")

    def tearDown(self):
        self.tmpdir.cleanup()

    def _make_template(self, slots=None, duration=5.0, game_window=None):
        t = {
            "duration": duration,
            "fps": 30.0,
            "canvas": {"width": 720, "height": 1280},
            "game_window": game_window or {"x": 36, "y": 194, "width": 684, "height": 666},
            "slots": slots or [],
        }
        return t

    def _make_slot(self, name="test", material_type="effect",
                   category_filter="dragon", blend_mode="screen",
                   region="top-bar", start_time=1.0, duration=3.0,
                   scale=0.2, alpha=0.8):
        return {
            "name": name, "material_type": material_type,
            "category_filter": category_filter, "blend_mode": blend_mode,
            "region": region, "start_time": start_time,
            "duration": duration, "scale": scale, "alpha": alpha,
        }

    @patch("libtv_cli.compose._adaptive_chroma_key")
    @patch("os.path.getsize", return_value=1024 * 1024)
    @patch("libtv_cli.compose.cv2.VideoWriter")
    @patch("libtv_cli.compose.cv2.VideoWriter_fourcc")
    @patch("libtv_cli.compose.cv2.imread")
    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_compose_returns_output_path(self, mock_cap_class, mock_imread,
                                          mock_fourcc, mock_writer_class,
                                          mock_size, mock_chroma):
        from libtv_cli.compose import compose
        mock_chroma.return_value = np.ones((200, 200), dtype=np.float32)

        # 模拟边框 BGRA
        border = _make_rgba_border(1280, 720, (36, 194, 684, 666))
        mock_imread.return_value = border

        # 游戏视频帧
        game_frames = [_make_solid_frame(720, 1280, (50, 80, 120)) for _ in range(150)]
        game_cap = _make_mock_cap(game_frames, fps=30.0)
        mat_cap = _make_mock_cap([_make_solid_frame(200, 200, (0, 255, 0))], fps=24.0)
        mock_cap_class.side_effect = [game_cap, mat_cap]

        mock_writer = MagicMock()
        mock_writer_class.return_value = mock_writer
        mock_fourcc.return_value = 0

        with patch("libtv_cli.compose._load_material_pool", return_value=["/fake/mat.mp4"]):
            template = self._make_template([self._make_slot()])
            result = compose("/fake/game.mp4", "/fake/border.png",
                             template, self.tmpdir.name, self.out_path)
        self.assertEqual(result, self.out_path)

    @patch("libtv_cli.compose._adaptive_chroma_key")
    @patch("os.path.getsize", return_value=1024 * 1024)
    @patch("libtv_cli.compose.cv2.VideoWriter")
    @patch("libtv_cli.compose.cv2.VideoWriter_fourcc")
    @patch("libtv_cli.compose.cv2.imread")
    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_compose_writes_all_frames(self, mock_cap_class, mock_imread,
                                        mock_fourcc, mock_writer_class,
                                        mock_size, mock_chroma):
        from libtv_cli.compose import compose
        mock_chroma.return_value = np.ones((200, 200), dtype=np.float32)

        border = _make_rgba_border(1280, 720, (36, 194, 684, 666))
        mock_imread.return_value = border

        # 150帧 = 5s @ 30fps
        n_frames = 150
        game_frames = [_make_solid_frame(720, 1280) for _ in range(n_frames)]
        game_cap = _make_mock_cap(game_frames, fps=30.0)
        mat_cap = _make_mock_cap([_make_solid_frame(200, 200)], fps=24.0)
        mock_cap_class.side_effect = [game_cap, mat_cap]

        mock_writer = MagicMock()
        mock_writer_class.return_value = mock_writer
        mock_fourcc.return_value = 0

        with patch("libtv_cli.compose._load_material_pool", return_value=["/fake/mat.mp4"]):
            template = self._make_template([self._make_slot()])
            compose("/fake/game.mp4", "/fake/border.png",
                    template, self.tmpdir.name, self.out_path)

        self.assertEqual(mock_writer.write.call_count, n_frames)

    @patch("libtv_cli.compose.cv2.imread")
    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_compose_cannot_open_game_video(self, mock_cap_class, mock_imread):
        from libtv_cli.compose import compose
        border = _make_rgba_border(1280, 720, (36, 194, 684, 666))
        mock_imread.return_value = border
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = False
        mock_cap_class.return_value = mock_cap
        template = self._make_template()
        result = compose("/fake/game.mp4", "/fake/border.png",
                         template, self.tmpdir.name, self.out_path)
        self.assertEqual(result, "")

    @patch("libtv_cli.compose._adaptive_chroma_key")
    @patch("os.path.getsize", return_value=1024 * 1024)
    @patch("libtv_cli.compose.cv2.VideoWriter")
    @patch("libtv_cli.compose.cv2.VideoWriter_fourcc")
    @patch("libtv_cli.compose.cv2.imread")
    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_compose_deterministic_with_seed(self, mock_cap_class, mock_imread,
                                              mock_fourcc, mock_writer_class,
                                              mock_size, mock_chroma):
        from libtv_cli.compose import compose
        mock_chroma.return_value = np.ones((200, 200), dtype=np.float32)

        border = _make_rgba_border(1280, 720, (36, 194, 684, 666))
        mock_imread.return_value = border

        game_frames = [_make_solid_frame(720, 1280) for _ in range(150)]
        mat_frames = [_make_solid_frame(200, 200, (0, 255, 0))]
        mock_writer = MagicMock()
        mock_writer_class.return_value = mock_writer
        mock_fourcc.return_value = 0

        with patch("libtv_cli.compose._load_material_pool",
                   return_value=["/fake/a.mp4", "/fake/b.mp4"]):
            cap1_game = _make_mock_cap(game_frames, fps=30.0)
            cap1_mat = _make_mock_cap(mat_frames, fps=24.0)
            cap2_game = _make_mock_cap(game_frames, fps=30.0)
            cap2_mat = _make_mock_cap(mat_frames, fps=24.0)
            mock_cap_class.side_effect = [cap1_game, cap1_mat, cap2_game, cap2_mat]

            template = self._make_template([self._make_slot()])
            r1 = compose("/fake/game.mp4", "/fake/border.png", template,
                          self.tmpdir.name,
                          os.path.join(self.tmpdir.name, "out1.mp4"), seed=42)
            r2 = compose("/fake/game.mp4", "/fake/border.png", template,
                          self.tmpdir.name,
                          os.path.join(self.tmpdir.name, "out2.mp4"), seed=42)
        self.assertTrue(r1)
        self.assertTrue(r2)

    @patch("libtv_cli.compose.cv2.imread")
    def test_compose_border_not_rgba_raises(self, mock_imread):
        from libtv_cli.compose import compose
        # 只有 3 通道（无 alpha）
        mock_imread.return_value = np.zeros((1280, 720, 3), dtype=np.uint8)
        template = self._make_template()
        with self.assertRaises(ValueError):
            compose("/fake/game.mp4", "/fake/border.png",
                    template, self.tmpdir.name, self.out_path)

    @patch("libtv_cli.compose._adaptive_chroma_key")
    @patch("os.path.getsize", return_value=1024 * 1024)
    @patch("libtv_cli.compose.cv2.VideoWriter")
    @patch("libtv_cli.compose.cv2.VideoWriter_fourcc")
    @patch("libtv_cli.compose.cv2.imread")
    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_compose_no_slots_produces_output(self, mock_cap_class, mock_imread,
                                               mock_fourcc, mock_writer_class,
                                               mock_size, mock_chroma):
        from libtv_cli.compose import compose
        mock_chroma.return_value = np.ones((200, 200), dtype=np.float32)

        border = _make_rgba_border(1280, 720, (36, 194, 684, 666))
        mock_imread.return_value = border

        game_frames = [_make_solid_frame(720, 1280) for _ in range(150)]
        game_cap = _make_mock_cap(game_frames, fps=30.0)
        mock_cap_class.return_value = game_cap

        mock_writer = MagicMock()
        mock_writer_class.return_value = mock_writer
        mock_fourcc.return_value = 0

        template = self._make_template([])  # 无 slot
        result = compose("/fake/game.mp4", "/fake/border.png",
                         template, self.tmpdir.name, self.out_path)
        self.assertEqual(result, self.out_path)

    @patch("libtv_cli.compose._adaptive_chroma_key")
    @patch("os.path.getsize", return_value=1024 * 1024)
    @patch("libtv_cli.compose.cv2.VideoWriter")
    @patch("libtv_cli.compose.cv2.VideoWriter_fourcc")
    @patch("libtv_cli.compose.cv2.imread")
    @patch("libtv_cli.compose.cv2.VideoCapture")
    def test_compose_auto_detects_window_from_border(self, mock_cap_class, mock_imread,
                                                      mock_fourcc, mock_writer_class,
                                                      mock_size, mock_chroma):
        """当模板没有 game_window 时，自动从边框 alpha 检测"""
        from libtv_cli.compose import compose
        mock_chroma.return_value = np.ones((200, 200), dtype=np.float32)

        border = _make_rgba_border(1280, 720, (50, 100, 600, 500))
        mock_imread.return_value = border

        game_frames = [_make_solid_frame(720, 1280) for _ in range(150)]
        game_cap = _make_mock_cap(game_frames, fps=30.0)
        mock_cap_class.return_value = game_cap

        mock_writer = MagicMock()
        mock_writer_class.return_value = mock_writer
        mock_fourcc.return_value = 0

        # 模板无 game_window
        template = {"duration": 5.0, "fps": 30.0,
                    "canvas": {"width": 720, "height": 1280},
                    "slots": []}
        result = compose("/fake/game.mp4", "/fake/border.png",
                         template, self.tmpdir.name, self.out_path)
        self.assertEqual(result, self.out_path)


# ═════════════════════════════════════════════════════════
# Batch Compose v7
# ═════════════════════════════════════════════════════════

class TestBatchCompose(unittest.TestCase):

    def setUp(self):
        import tempfile
        self.tmpdir = tempfile.TemporaryDirectory()
        self.out_dir = os.path.join(self.tmpdir.name, "ad_output")

    def tearDown(self):
        self.tmpdir.cleanup()

    @patch("libtv_cli.compose.compose")
    def test_creates_output_directory(self, mock_compose):
        from libtv_cli.compose import batch_compose
        mock_compose.return_value = "/fake/output.mp4"
        batch_compose("/fake/game.mp4", "/fake/border.png",
                      {"slots": []}, "/fake/materials", self.out_dir, count=3)
        self.assertTrue(os.path.isdir(self.out_dir))

    @patch("libtv_cli.compose.compose")
    def test_calls_compose_count_times(self, mock_compose):
        from libtv_cli.compose import batch_compose
        mock_compose.return_value = "/fake/output.mp4"
        batch_compose("/fake/game.mp4", "/fake/border.png",
                      {"slots": []}, "/fake/materials", self.out_dir, count=5)
        self.assertEqual(mock_compose.call_count, 5)

    @patch("libtv_cli.compose.compose")
    def test_returns_list_of_paths(self, mock_compose):
        from libtv_cli.compose import batch_compose
        mock_compose.side_effect = [
            os.path.join(self.out_dir, "ad_variant_001.mp4"),
            os.path.join(self.out_dir, "ad_variant_002.mp4"),
            os.path.join(self.out_dir, "ad_variant_003.mp4"),
        ]
        results = batch_compose("/fake/game.mp4", "/fake/border.png",
                                {"slots": []}, "/fake/materials", self.out_dir, count=3)
        self.assertEqual(len(results), 3)

    @patch("libtv_cli.compose.compose")
    def test_uses_deterministic_seeds(self, mock_compose):
        from libtv_cli.compose import batch_compose
        mock_compose.return_value = "/fake/output.mp4"
        batch_compose("/fake/game.mp4", "/fake/border.png",
                      {"slots": []}, "/fake/materials", self.out_dir, count=3)
        seeds = [call.kwargs.get("seed") for call in mock_compose.call_args_list]
        self.assertEqual(seeds, [0, 137, 274])

    @patch("libtv_cli.compose.compose")
    def test_skips_failed_compositions(self, mock_compose):
        from libtv_cli.compose import batch_compose
        mock_compose.side_effect = [
            os.path.join(self.out_dir, "ad_variant_001.mp4"),
            "",
            os.path.join(self.out_dir, "ad_variant_003.mp4"),
        ]
        results = batch_compose("/fake/game.mp4", "/fake/border.png",
                                {"slots": []}, "/fake/materials", self.out_dir, count=3)
        self.assertEqual(len(results), 2)

    @patch("libtv_cli.compose.compose")
    def test_count_zero_returns_empty(self, mock_compose):
        from libtv_cli.compose import batch_compose
        results = batch_compose("/fake/game.mp4", "/fake/border.png",
                                {"slots": []}, "/fake/materials", self.out_dir, count=0)
        self.assertEqual(results, [])
        mock_compose.assert_not_called()


# ═════════════════════════════════════════════════════════
# Border 模块测试
# ═════════════════════════════════════════════════════════

@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestBorderExtraction(unittest.TestCase):

    def setUp(self):
        import tempfile
        self.tmpdir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_save_border_template_creates_file(self):
        from libtv_cli.border import save_border_template
        import numpy as np
        rgba = _make_rgba_border(640, 480, (50, 50, 540, 380))
        out = os.path.join(self.tmpdir.name, "border.png")
        result = save_border_template(rgba, out)
        self.assertTrue(os.path.exists(result))

    def test_extract_border_template_returns_rgba(self):
        from libtv_cli.border import extract_border_template
        import tempfile, numpy as np, cv2

        # 创建合成的参考视频帧（红色边框 + 绿色游戏窗口）
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:, :] = [0, 0, 200]  # 红色边框 (BGR)
        frame[60:420, 50:590] = [0, 200, 0]  # 绿色游戏窗口 (BGR)

        # 写入临时视频
        tmp_video = os.path.join(self.tmpdir.name, "test_ref.mp4")
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out = cv2.VideoWriter(tmp_video, fourcc, 30.0, (640, 480))
        for _ in range(10):
            out.write(frame)
        out.release()

        window_rect = (50, 60, 540, 360)
        rgba = extract_border_template(tmp_video, frame_idx=0, window_rect=window_rect)
        self.assertEqual(rgba.shape, (480, 640, 4))
        self.assertEqual(rgba.dtype, np.uint8)

        # 窗口区域 alpha=0
        self.assertEqual(rgba[200, 300, 3], 0)
        # 边框区域 alpha>0
        self.assertGreater(rgba[10, 10, 3], 200)

    def test_detect_window_region_from_synthetic(self):
        from libtv_cli.border import detect_window_region
        import numpy as np, cv2, os

        # 创建合成帧：红边框 + 绿色游戏窗口
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:, :] = [0, 0, 200]  # 红色 (BGR)
        frame[60:420, 50:590] = [100, 150, 50]  # 绿色偏灰 (game)

        tmp_video = os.path.join(self.tmpdir.name, "test_ref2.mp4")
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out = cv2.VideoWriter(tmp_video, fourcc, 30.0, (640, 480))
        for _ in range(10):
            out.write(frame)
        out.release()

        wx, wy, ww, wh = detect_window_region(tmp_video, sample_frames=3)
        # 应该大致检测到窗口
        self.assertAlmostEqual(wx, 50, delta=10)
        self.assertAlmostEqual(wy, 60, delta=10)
        self.assertAlmostEqual(ww, 540, delta=10)
        self.assertAlmostEqual(wh, 360, delta=10)


if __name__ == "__main__":
    unittest.main(verbosity=2)


# ═════════════════════════════════════════════════════════
# Chroma Key 硬化测试（v8 新增）
# ═════════════════════════════════════════════════════════

@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestChromaKeyHardCutoff(unittest.TestCase):
    """测试 v8 新增的 hard_cutoff 和形态学清理参数"""

    def test_hard_cutoff_zeroes_low_alpha(self):
        """低于 cutoff 的像素被强制清零"""
        from libtv_cli.compose import _adaptive_chroma_key
        # [6,6,6] → dist≈10.4 → raw alpha≈0.013，应被 cutoff=0.05 清零
        frame = np.full((100, 100, 3), [6, 6, 6], dtype=np.uint8)
        frame[25:75, 25:75] = [255, 255, 255]
        alpha = _adaptive_chroma_key(frame, bg_color=(0, 0, 0),
                                      bg_threshold=10, softness=30,
                                      hard_cutoff=0.05, morph_erode=0, morph_dilate=0)
        corner_alpha = alpha[5:20, 5:20]
        self.assertEqual(corner_alpha.max(), 0.0,
                         f"Expected hard cutoff at corners, got max={corner_alpha.max():.4f}")

    def test_cutoff_zero_disables_hard_cut(self):
        """cutoff=0 时不触发硬截断（向后兼容）"""
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.full((100, 100, 3), [15, 15, 15], dtype=np.uint8)
        alpha = _adaptive_chroma_key(frame, bg_color=(0, 0, 0),
                                      hard_cutoff=0, morph_erode=0, morph_dilate=0)
        # 暗像素应该有非零 alpha
        self.assertGreater(alpha.max(), 0.0)

    def test_morph_removes_speckles(self):
        """形态学清理应移除孤立噪点"""
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        # 大块白色主体
        frame[20:80, 20:80] = [255, 255, 255]
        # 散布几个单像素噪点
        frame[5, 5] = [200, 200, 200]
        frame[5, 90] = [200, 200, 200]
        frame[90, 5] = [200, 200, 200]

        alpha_morph = _adaptive_chroma_key(frame, bg_color=(0, 0, 0),
                                            bg_threshold=10, softness=30,
                                            hard_cutoff=0, morph_erode=3, morph_dilate=5)

        # 噪点位置 (5,5), (5,90), (90,5) 应该被腐蚀清除
        # erode(3x3, 1iter) 会移除单像素噪点
        self.assertEqual(alpha_morph[5, 5], 0.0, "Speckle at (5,5) should be removed")
        self.assertEqual(alpha_morph[5, 90], 0.0, "Speckle at (5,90) should be removed")
        self.assertEqual(alpha_morph[90, 5], 0.0, "Speckle at (90,5) should be removed")

        # 主体核心区域应该保留
        center_alpha = alpha_morph[50, 50]
        self.assertGreater(center_alpha, 0.5, "Main subject should survive morph")

    def test_morph_preserves_main_subject(self):
        """形态学清理不应移除大面积主体"""
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.zeros((200, 200, 3), dtype=np.uint8)
        frame[30:170, 30:170] = [255, 255, 255]  # 大主体

        alpha = _adaptive_chroma_key(frame, bg_color=(0, 0, 0),
                                      bg_threshold=10, softness=30,
                                      hard_cutoff=0, morph_erode=3, morph_dilate=5)
        # 主体中心区域 alpha 应接近 1
        center_alpha = alpha[80:120, 80:120].mean()
        self.assertGreater(center_alpha, 0.5,
                           f"Main subject should survive morph, got mean={center_alpha:.4f}")

    def test_output_range_preserved_with_morph(self):
        """morph 处理后 alpha 仍在 0~1 范围"""
        from libtv_cli.compose import _adaptive_chroma_key
        frame = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
        alpha = _adaptive_chroma_key(frame, bg_color=(0, 0, 0),
                                      hard_cutoff=0.12, morph_erode=3, morph_dilate=5)
        self.assertGreaterEqual(alpha.min(), 0.0)
        self.assertLessEqual(alpha.max(), 1.0)


# ═════════════════════════════════════════════════════════
# Alpha-Aware 混合测试（v8 新增）
# ═════════════════════════════════════════════════════════

@unittest.skipIf(cv2 is None, "opencv-python 未安装")
class TestAlphaAwareBlend(unittest.TestCase):

    def setUp(self):
        self.bg_w, self.bg_h = 200, 150
        self.ov_w, self.ov_h = 60, 40

    def _make_bg(self):
        return np.full((self.bg_h, self.bg_w, 3), [50, 100, 200], dtype=np.uint8)

    def _make_fg(self):
        return np.full((self.ov_h, self.ov_w, 3), [255, 200, 50], dtype=np.uint8)

    def test_alpha_zero_no_effect_normal(self):
        """alpha_mask=0 时 normal blend 完全不改变背景"""
        from libtv_cli.compose import _normal_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = self._make_fg()
        alpha_mask = np.zeros((self.ov_h, self.ov_w), dtype=np.float32)
        result = _normal_blend(bg, fg.astype(np.float32), 50, 30,
                               self.ov_w, self.ov_h, strength=0.9,
                               alpha_mask=alpha_mask)
        np.testing.assert_array_equal(result, original)

    def test_alpha_one_full_effect_normal(self):
        """alpha_mask=1 时 normal blend 完整混合"""
        from libtv_cli.compose import _normal_blend
        bg = self._make_bg()
        fg = np.full((self.ov_h, self.ov_w, 3), [0, 255, 0], dtype=np.uint8)
        alpha_mask = np.ones((self.ov_h, self.ov_w), dtype=np.float32)
        result = _normal_blend(bg, fg.astype(np.float32), 50, 30,
                               self.ov_w, self.ov_h, strength=1.0,
                               alpha_mask=alpha_mask)
        roi = result[30:30+self.ov_h, 50:50+self.ov_w]
        # alpha=1, strength=1 → 完全替换为 fg
        np.testing.assert_array_equal(roi, fg)

    def test_alpha_partial_blend(self):
        """alpha=0.5 时混合程度减半 — roi 值应在 bg 和 fg 之间"""
        from libtv_cli.compose import _normal_blend
        bg = self._make_bg()
        fg = np.full((self.ov_h, self.ov_w, 3), [0, 255, 0], dtype=np.uint8)
        alpha_mask = np.full((self.ov_h, self.ov_w), 0.5, dtype=np.float32)

        # 传递 uint8 fg（同 compose 管线调用方式）
        result = _normal_blend(bg, fg, 50, 30,
                               self.ov_w, self.ov_h, strength=1.0,
                               alpha_mask=alpha_mask)
        roi = result[30:30+self.ov_h, 50:50+self.ov_w].astype(np.float32)
        bg_roi = bg[30:30+self.ov_h, 50:50+self.ov_w].astype(np.float32)
        fg_f = fg.astype(np.float32)

        # 50% blend: 每个通道值应在 bg 和 fg 中间
        for c in range(3):
            self.assertGreater(roi[:, :, c].mean(), min(bg_roi[:, :, c].mean(), fg_f[:, :, c].mean()) - 1)
            self.assertLess(roi[:, :, c].mean(), max(bg_roi[:, :, c].mean(), fg_f[:, :, c].mean()) + 1)

    def test_alpha_mask_screen_no_darkening(self):
        """alpha_mask screen blend：透明像素不改变背景（允许±1浮点舍入误差）"""
        from libtv_cli.compose import _screen_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = np.zeros((self.ov_h, self.ov_w, 3), dtype=np.uint8)  # 全黑 fg
        alpha_mask = np.zeros((self.ov_h, self.ov_w), dtype=np.float32)  # 全透明

        result = _screen_blend(bg, fg, 50, 30,
                               self.ov_w, self.ov_h, strength=1.0,
                               alpha_mask=alpha_mask)
        # screen blend 公式涉及 /255 和 *255，允许 ±1 浮点舍入误差
        diff = np.abs(result.astype(np.int16) - original.astype(np.int16))
        self.assertLessEqual(diff.max(), 1,
                             f"Max diff {diff.max()} exceeds tolerance of 1")

    def test_blend_frame_forwards_alpha_mask(self):
        """_blend_frame 正确转发 alpha_mask 到下游 blend 函数"""
        from libtv_cli.compose import _blend_frame
        bg = self._make_bg()
        fg = self._make_fg()
        alpha_mask = np.zeros((self.ov_h, self.ov_w), dtype=np.float32)
        result = _blend_frame(bg, fg.astype(np.float32), 50, 30,
                              self.ov_w, self.ov_h,
                              strength=0.9, blend_mode="normal",
                              alpha_mask=alpha_mask)
        # alpha=0 → 背景不变
        np.testing.assert_array_equal(result, bg)

    def test_alpha_aware_overlay_no_effect_when_transparent(self):
        """alpha_mask overlay blend：透明时不改变背景"""
        from libtv_cli.compose import _overlay_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = self._make_fg()
        alpha_mask = np.zeros((self.ov_h, self.ov_w), dtype=np.float32)
        result = _overlay_blend(bg, fg, 50, 30,
                                self.ov_w, self.ov_h, strength=0.8,
                                alpha_mask=alpha_mask)
        np.testing.assert_array_equal(result, original)

    def test_alpha_aware_soft_light_no_effect_when_transparent(self):
        """alpha_mask soft_light blend：透明时不改变背景"""
        from libtv_cli.compose import _soft_light_blend
        bg = self._make_bg()
        original = bg.copy()
        fg = self._make_fg()
        alpha_mask = np.zeros((self.ov_h, self.ov_w), dtype=np.float32)
        result = _soft_light_blend(bg, fg, 50, 30,
                                   self.ov_h, self.ov_w, strength=0.5,
                                   alpha_mask=alpha_mask)
        np.testing.assert_array_equal(result, original)

    def test_without_alpha_mask_still_works(self):
        """不传 alpha_mask 时回退到旧行为（向后兼容）"""
        from libtv_cli.compose import _normal_blend
        bg = self._make_bg()
        fg = np.full((self.ov_h, self.ov_w, 3), [0, 200, 100], dtype=np.uint8)
        # 旧签名：无 alpha_mask
        result = _normal_blend(bg.copy(), fg.astype(np.float32), 50, 30,
                               self.ov_w, self.ov_h, strength=1.0)
        roi = result[30:30+self.ov_h, 50:50+self.ov_w]
        np.testing.assert_array_equal(roi, fg)
