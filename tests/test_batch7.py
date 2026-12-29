import os
import subprocess
import tempfile
import unittest

from wj5666619.common.proc import NW
from wj5666619.media.ffmpeg import effects
from wj5666619.media.ffmpeg.locate import ffmpeg_path
from wj5666619.media.ffmpeg.run import run_ffmpeg


def _arg(args, flag):
    return args[args.index(flag) + 1] if flag in args else ""


class EffectArgTests(unittest.TestCase):
    def test_reverse_args(self):
        args = effects.reverse_args("in.mp4", "out.mp4")
        self.assertEqual(_arg(args, "-vf"), "reverse")
        self.assertIn("libx264", args)

    def test_speed_args_setpts(self):
        args = effects.speed_args("in.mp4", "out.mp4", 2.0)
        self.assertEqual(_arg(args, "-vf"), "setpts=PTS/2")
        # 边界夹取
        low = effects.speed_args("in.mp4", "out.mp4", 0.01)
        self.assertEqual(_arg(low, "-vf"), "setpts=PTS/0.05")
        high = effects.speed_args("in.mp4", "out.mp4", 99.0)
        self.assertEqual(_arg(high, "-vf"), "setpts=PTS/8")

    def test_fade_args_locate_out(self):
        args = effects.fade_args("in.mp4", "out.mp4", duration=2.0,
                                 in_dur=0.5, out_dur=0.5)
        vf = _arg(args, "-vf")
        self.assertIn("fade=t=in:st=0:d=0.5", vf)
        self.assertIn("fade=t=out:st=1.5:d=0.5", vf)

    def test_fade_args_disabled_in(self):
        args = effects.fade_args("in.mp4", "out.mp4", fade_in=False,
                                 fade_out=False, duration=2.0)
        self.assertEqual(_arg(args, "-vf"), "null")

    def test_zoom_args_fixed_size(self):
        args = effects.zoom_args("in.mp4", "out.mp4", "in", 1.5, 160, 120)
        vf = _arg(args, "-vf")
        self.assertIn("zoompan", vf)
        self.assertIn("s=160x120", vf)
        out = effects.zoom_args("in.mp4", "out.mp4", "out", 1.5, 160, 120)
        self.assertIn("on", _arg(out, "-vf"))

    def test_gif_palette_branch(self):
        args = effects.reverse_args("in.mp4", "out.gif", "gif")
        vf = _arg(args, "-vf")
        self.assertIn("palettegen", vf)
        self.assertIn("paletteuse", vf)

    def test_flip_args(self):
        self.assertEqual(_arg(effects.flip_args("a", "o", "h"), "-vf"), "hflip")
        self.assertEqual(_arg(effects.flip_args("a", "o", "v"), "-vf"), "vflip")

    def test_rotate_args_clamped(self):
        vf = _arg(effects.rotate_args("a", "o", 10), "-vf")
        self.assertIn("rotate=10", vf)
        vf_big = _arg(effects.rotate_args("a", "o", 99), "-vf")
        self.assertIn("rotate=45", vf_big)

    def test_xfade_args(self):
        args = effects.xfade_args("a.mp4", "b.mp4", "out.mp4",
                                  transition="wipeleft", offset=0.6, duration=0.4)
        self.assertEqual(args.count("-i"), 2)
        fc = _arg(args, "-filter_complex")
        self.assertIn("xfade", fc)
        self.assertIn("transition=wipeleft", fc)
        self.assertIn("offset=0.6", fc)
        self.assertIn("duration=0.4", fc)

    def test_xfade_bad_transition_falls_back(self):
        args = effects.xfade_args("a.mp4", "b.mp4", "out.mp4", transition="nope")
        self.assertIn("transition=fade", _arg(args, "-filter_complex"))


class EffectRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = os.path.join(self.tmp, "src.mp4")
        self.src_b = os.path.join(self.tmp, "src_b.mp4")
        for path in (self.src, self.src_b):
            subprocess.run(
                [ffmpeg_path(), "-v", "error", "-f", "lavfi",
                 "-i", "testsrc=size=160x120:rate=15:duration=1",
                 "-pix_fmt", "yuv420p", "-y", path],
                check=True, **NW)

    def _run(self, args):
        out = args[-1]
        rc, err = run_ffmpeg(args)
        self.assertEqual(rc, 0, err)
        self.assertGreater(os.path.getsize(out), 0)

    def test_all_modes_encode(self):
        self._run(effects.reverse_args(self.src, os.path.join(self.tmp, "r.mp4")))
        self._run(effects.speed_args(self.src, os.path.join(self.tmp, "s.mp4"), 2.0))
        self._run(effects.fade_args(self.src, os.path.join(self.tmp, "f.mp4"),
                                    duration=1.0))
        self._run(effects.zoom_args(self.src, os.path.join(self.tmp, "z.mp4"),
                                   "in", 1.4, 160, 120))
        self._run(effects.zoom_args(self.src, os.path.join(self.tmp, "zo.mp4"),
                                   "out", 1.4, 160, 120))
        self._run(effects.flip_args(self.src, os.path.join(self.tmp, "h.mp4"), "h"))
        self._run(effects.flip_args(self.src, os.path.join(self.tmp, "v.mp4"), "v"))
        self._run(effects.rotate_args(self.src, os.path.join(self.tmp, "r.mp4"), 10))
        self._run(effects.xfade_args(self.src, self.src_b,
                                      os.path.join(self.tmp, "xf.mp4"),
                                      transition="fade", offset=0.5, duration=0.5))
        self._run(effects.speed_args(self.src, os.path.join(self.tmp, "g.gif"), 1.0, "gif"))


if __name__ == "__main__":
    unittest.main()
