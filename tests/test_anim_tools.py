import os
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from wj5666619.media.image import anim_tools
from wj5666619.media.image.avatar_crop import square_avatar


def _make_gif(path, colors, durations, trailer=b";"):
    ims = [Image.new("RGB", (40, 30), c) for c in colors]
    ims[0].save(path, save_all=True, append_images=ims[1:],
                duration=durations, loop=0)
    if trailer == b"!":
        raw = Path(path).read_bytes()
        Path(path).write_bytes(raw[:-1] + b"!")


def _durations(path):
    out = []
    with Image.open(path) as im:
        for i in range(im.n_frames):
            im.seek(i)
            out.append(im.info["duration"])
    return out


class AnimTools(unittest.TestCase):
    def test_boomerang_frame_order(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            _make_gif(src, ["blue", "red", "green", "yellow"], [40, 60, 80, 100])
            out = Path(folder) / "out.gif"
            count = anim_tools.boomerang(src, out)
            self.assertEqual(count, 6)
            self.assertEqual(_durations(out), [40, 60, 80, 100, 80, 60])
            with Image.open(out) as im:
                self.assertEqual(im.n_frames, 6)

    def test_boomerang_needs_two_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "one.gif"
            Image.new("RGB", (40, 30), "blue").save(src)
            out = Path(folder) / "out.gif"
            with self.assertRaises(ValueError):
                anim_tools.boomerang(src, out)

    def test_speed_up_and_down(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            _make_gif(src, ["blue", "red", "green"], [40, 60, 120])
            fast = Path(folder) / "fast.gif"
            anim_tools.change_speed(src, fast, 2.0)
            self.assertEqual(_durations(fast), [20, 30, 60])
            slow = Path(folder) / "slow.gif"
            anim_tools.change_speed(src, slow, 0.5)
            self.assertEqual(_durations(slow), [80, 120, 240])

    def test_speed_rejects_invalid_factor(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            _make_gif(src, ["blue", "red"], [40, 60])
            out = Path(folder) / "out.gif"
            with self.assertRaises(ValueError):
                anim_tools.change_speed(src, out, 0)

    def test_extract_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            _make_gif(src, ["blue", "red", "green"], [40, 60, 80])
            frames = anim_tools.extract_gif_frames(src, folder)
            self.assertEqual(len(frames), 3)
            for frame in frames:
                with Image.open(frame) as im:
                    self.assertEqual(im.size, (40, 30))

    def test_boomerang_reads_steam_trailer(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            _make_gif(src, ["blue", "red", "green", "yellow"],
                      [40, 60, 80, 100], trailer=b"!")
            out = Path(folder) / "out.gif"
            count = anim_tools.boomerang(src, out)
            self.assertEqual(count, 6)

    def test_merge_gifs_and_still(self):
        with tempfile.TemporaryDirectory() as folder:
            a = Path(folder) / "a.gif"
            b = Path(folder) / "b.gif"
            still = Path(folder) / "still.png"
            _make_gif(a, ["blue", "red"], [40, 60])
            _make_gif(b, ["green"], [80])
            Image.new("RGB", (100, 200), "white").save(still)
            out = Path(folder) / "merged.gif"
            count = anim_tools.merge_gifs([a, b, still], out)
            self.assertEqual(count, 4)
            self.assertEqual(_durations(out), [40, 60, 80, 100])
            with Image.open(out) as im:
                self.assertEqual(im.n_frames, 4)
                self.assertEqual(im.size, (100, 200))  # 统一到最大画布

    def test_merge_empty_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                anim_tools.merge_gifs([], Path(folder) / "x.gif")

    def test_reverse_frame_order(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            _make_gif(src, ["blue", "red", "green"], [40, 60, 80])
            out = Path(folder) / "rev.gif"
            count = anim_tools.reverse_gif(src, out)
            self.assertEqual(count, 3)
            # 增量帧编码器读回需叠加合成，这里只校验帧数与延迟反转。
            self.assertEqual(_durations(out), [80, 60, 40])
            with Image.open(out) as im:
                self.assertEqual(im.n_frames, 3)

    def test_reverse_needs_two_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "one.gif"
            Image.new("RGB", (40, 30), "blue").save(src)
            with self.assertRaises(ValueError):
                anim_tools.reverse_gif(src, Path(folder) / "out.gif")

    def test_mirror_horizontal(self):
        # 纯 PIL 层验证左右翻转
        im = Image.new("RGB", (40, 30), "blue")
        im.paste("red", (0, 0, 20, 30))
        flipped = im.transpose(Image.FLIP_LEFT_RIGHT)
        self.assertEqual(flipped.getpixel((2, 15)), (0, 0, 255))
        self.assertEqual(flipped.getpixel((38, 15)), (255, 0, 0))
        # GIF 路径：帧数与尺寸保持不变
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            im.save(src, save_all=True, append_images=[im.copy()], duration=[40, 40])
            out = Path(folder) / "mirror.gif"
            count = anim_tools.mirror_gif(src, out, "horizontal")
            self.assertGreaterEqual(count, 1)
            with Image.open(out) as im2:
                self.assertEqual(im2.size, (40, 30))

    def test_mirror_vertical(self):
        # 纯 PIL 层验证上下翻转
        im = Image.new("RGB", (40, 30), "blue")
        im.paste("red", (0, 0, 40, 15))
        flipped = im.transpose(Image.FLIP_TOP_BOTTOM)
        self.assertEqual(flipped.getpixel((20, 2)), (0, 0, 255))
        self.assertEqual(flipped.getpixel((20, 28)), (255, 0, 0))
        # GIF 路径：帧数与尺寸保持不变
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            im.save(src, save_all=True, append_images=[im.copy()], duration=[40, 40])
            out = Path(folder) / "mirror_v.gif"
            anim_tools.mirror_gif(src, out, "vertical")
            with Image.open(out) as im2:
                self.assertEqual(im2.size, (40, 30))

    def test_seamless_loop_keeps_frame_count(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.gif"
            _make_gif(src, ["blue", "red", "green", "yellow"], [40, 60, 80, 100])
            out = Path(folder) / "loop.gif"
            count = anim_tools.seamless_loop(src, out, overlap=0.25)
            self.assertEqual(count, 4)
            with Image.open(out) as im:
                self.assertEqual(im.n_frames, 4)
                self.assertEqual(im.size, (40, 30))

    def test_seamless_loop_needs_three_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "one.gif"
            Image.new("RGB", (40, 30), "blue").save(src)
            with self.assertRaises(ValueError):
                anim_tools.seamless_loop(src, Path(folder) / "out.gif")


class AvatarCrop(unittest.TestCase):
    def test_center_square_and_resize(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "pic.png"
            Image.new("RGB", (80, 50), "orange").save(src)
            square = square_avatar(src, side=0)
            self.assertEqual(square.size, (50, 50))
            avatar = square_avatar(src, side=184)
            self.assertEqual(avatar.size, (184, 184))
            self.assertEqual(avatar.mode, "RGBA")


if __name__ == "__main__":
    unittest.main()
