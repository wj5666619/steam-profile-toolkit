import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from wj5666619.media.image.template_gif import GifWriter, fit_files


def write(path, frames, delays):
    with path.open("wb") as file:
        writer = GifWriter(file,256)
        for frame, delay in zip(frames,delays):
            writer.add(frame,delay)
        writer.finish()


class TemplateGifTests(unittest.TestCase):
    def test_changes_and_transparency(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)/"test.gif"
            frames = []
            for i in range(8):
                frame = Image.new("RGBA",(64,64),"navy" if i not in (0,4,5) else (0,0,0,0))
                frame.putpixel((i,5),(255,0,0,255))
                frames.append(frame)
            frames.insert(3,frames[2])
            write(dest,frames,[40]*len(frames))
            with Image.open(dest) as src:
                self.assertEqual(src.n_frames,len(frames))
                for i,frame in enumerate(frames):
                    src.seek(i)
                    rendered = src.convert("RGBA")
                    self.assertEqual(rendered.getchannel("A").tobytes(),frame.getchannel("A").tobytes())
                    self.assertEqual(Image.alpha_composite(frame,rendered).tobytes(),frame.tobytes())

    def test_budget_and_sync(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder)/name for name in ("a.gif","b.gif")]
            delays = [40,60]*10
            for path,width in zip(paths,(160,32)):
                write(path,[Image.effect_noise((width,120),50).convert("RGBA") for _ in delays],delays)
            limit = 110000
            with patch("wj5666619.media.image.template_gif.LIMIT",limit):
                self.assertIsNone(fit_files(paths,delays,256,lambda:True,lambda _:None))
                self.assertGreater(paths[0].stat().st_size,limit)
                fit_files(paths,delays,256,lambda:False,lambda _:None)
            times = []
            for path in paths:
                self.assertLess(path.stat().st_size,limit)
                with Image.open(path) as im:
                    ds = []
                    for i in range(im.n_frames):
                        im.seek(i)
                        ds.append(im.info["duration"])
                    self.assertEqual(sum(ds),sum(delays))
                    times.append(ds)
            self.assertEqual(*times)
