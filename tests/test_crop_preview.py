import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image
from PySide6.QtWidgets import QApplication
from wj5666619.jobs.crop_player import CropPlayer
from wj5666619.ui.widgets.preview import PreviewWidget


class CropPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_physical_pixels(self):
        view = PreviewWidget()
        view.set_image(Image.new("RGB", (1920, 1080)))
        with patch.object(view, "devicePixelRatioF", return_value=1.5):
            result = view._display_pixmap(view._pixmap, 1280, 720)
            self.assertEqual((result.width(), result.height()), (1920, 1080))
            self.assertEqual(result.devicePixelRatio(), 1.5)
        for full in (True, False):
            view.set_full_view(full)
            self.assertFalse(view.grab().isNull())

    def test_stream_keeps_detail_and_stops(self):
        view = PreviewWidget()
        player = CropPlayer(view, self.fail)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "动画.gif"
            first = Image.new("RGB", (960, 540), "red")
            second = Image.new("RGB", first.size, "green")
            first.save(path, save_all=True, append_images=[second], duration=150, loop=0)
            try:
                player.play(str(path), first, first.size)
                worker = player.worker
                self.assertEqual(worker.size, first.size)
                for _ in range(10):
                    self.assertEqual(len(worker.frames.get(timeout=5)), 960 * 540 * 4)
                self.assertLessEqual(worker.frames.maxsize, 3)
                player.play("静态.png", second, second.size)
                self.assertFalse(worker.isRunning())
            finally:
                player.stop()
                view.close()

