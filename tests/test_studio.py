"""Exercise the real widget signals and worker, without opening a desktop window."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
from PIL import Image
from wj5666619.common.proc import NW
from wj5666619.media.ffmpeg.locate import ffmpeg_path
from wj5666619.media.image.template import ART, FREE, GUIDE, FEATURE, save_bundle, read_set
from wj5666619.ui.widgets.template_editor import TemplateEditor, blank_document


class Studio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.e = TemplateEditor(lambda: None, lambda: None)
        self.e.library = self.root
        self.e.warn = lambda error: self.fail(str(error))
        self.e.show()
        self.app.processEvents()
        self.addCleanup(self.e.close)

    def wait(self):
        loop = QEventLoop()
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(loop.quit)
        self.e.job.finished.connect(loop.quit)
        timer.start(15000)
        loop.exec()
        self.app.processEvents()
        self.assertIsNone(self.e.job)
        self.assertNotIn("失败", self.e.status.text())

    def test_edit(self):
        e = self.e
        e.create()
        e.assign(Image.linear_gradient("L").convert("RGBA"))
        self.assertIsNotNone(e.scene.source(e.doc["layers"][0]))
        e.duplicate()
        self.assertTrue(
            e.layers.model().moveRow(e.layers.rootIndex(), 0, e.layers.rootIndex(), 2)
        )
        self.assertEqual(e.layers.currentRow(), 1)
        e.fields["locked"].setChecked(True)
        self.assertFalse(e.fields["x"].isEnabled())
        e.remove()
        self.assertEqual(e.layers.count(), 2)
        e.fields["locked"].setChecked(False)
        e.remove()
        self.assertEqual(e.layers.count(), 1)
        path = self.root / "共享.neko"
        save_bundle(path, e.doc, e.assets, e.frame())
        e.dirty = False
        # 模板库下拉改为读 data/template/Neko_tpl；此处用自定义目录验证「打开」
        e.list_presets()
        self.assertEqual(e.preset_kind.count(), 3)
        e.preset_box.addItem("共享", str(path))
        e.preset_box.setCurrentIndex(e.preset_box.count() - 1)
        e.open_preset()
        self.assertEqual(e.doc["name"], "无")
        self.assertEqual(e.frame().size, (160, 160))

    def test_guide_resolution_and_hole(self):
        e = self.e
        e.create()
        e.assign(Image.linear_gradient("L").resize((1000, 1000)).convert("RGBA"))
        factor = e.preview_factor(4.5)
        hi = e.frame(factor)
        self.assertEqual(hi.size, (800, 800))
        # 唱片旋转不再带中心轴孔：中心应不透明
        self.assertEqual(hi.getpixel((400, 400))[3], 255)
        self.assertEqual(e.frame().size, (160, 160))
        self.assertEqual(e.frame().getpixel((80, 80))[3], 255)
        e.start(self.root / "ring.png")
        self.wait()
        with Image.open(self.root / "ring.png") as out:
            self.assertEqual(out.size, (160, 160))
            self.assertEqual(out.getpixel((80, 80))[3], 255)

    def test_text_and_fallback(self):
        e = self.e
        e.assign(Image.new("RGBA", (160, 160), "black"))
        e.add(text="Cherry")
        e.tabs.setCurrentIndex(2)
        e.layers.itemDoubleClicked.emit(e.layers.currentItem())
        self.assertEqual(e.tabs.currentIndex(), 2)
        self.assertEqual(e.fields["text"].selectedText(), "Cherry")
        e.current["typeface"] = "MissingTestFont123"
        e.reset(e.doc, e.assets)
        self.assertIn("MissingTestFont123", e.status.text())
        self.assertEqual(e.current["typeface"], "MissingTestFont123")

    def test_centered_circle(self):
        from wj5666619.ui.widgets.mask_editor import MaskEditor

        for size, box in [
            ((160, 160), (0, 0, 160, 160)),
            ((320, 160), (80, 0, 240, 160)),
            ((160, 320), (0, 80, 160, 240)),
            ((161, 161), (0, 0, 161, 161)),
        ]:
            with self.subTest(size=size):
                dialog = MaskEditor(self.e, Image.new("RGBA", size, "red"))
                dialog.center_button.click()
                self.assertEqual(dialog.mask.getbbox(), box)
                self.assertEqual(dialog.mask.getpixel((0, 0)), 0)
                self.assertEqual(
                    dialog.mask.getpixel((size[0] // 2, size[1] // 2)), 255
                )
                dialog.undo()
                self.assertEqual(dialog.mask.getextrema(), (255, 255))
                dialog.redo()
                self.assertEqual(dialog.mask.getbbox(), box)
                dialog.close()

    def test_manual_circle(self):
        from wj5666619.ui.widgets.mask_editor import MaskEditor

        dialog = MaskEditor(self.e, Image.new("RGBA", (240, 160), "red"))
        dialog.choose(6)
        from PySide6.QtCore import Qt,QPoint
        from PySide6.QtTest import QTest
        dialog.show()
        self.app.processEvents()
        canvas=dialog.canvas
        k,offset=canvas.transform()
        def point(x,y):
            return QPoint(round(offset.x()+x*k),round(offset.y()+y*k))
        QTest.mousePress(canvas,Qt.LeftButton,pos=point(20,20))
        QTest.mouseMove(canvas,point(100,130))
        canvas.grab()
        QTest.mouseRelease(canvas,Qt.LeftButton,pos=point(100,130))
        self.assertEqual(dialog.mask.getbbox(),(20,20,100,100))
        dialog.shape([(100, 80), (130, 120)])
        self.assertEqual(dialog.mask.getbbox(), (100, 80, 130, 110))
        dialog.shape([(20, 60), (200, 120)])
        self.assertEqual(dialog.mask.getbbox(), (20, 60, 80, 120))
        for end, expected in [
            ((60, 20), (60, 40, 100, 80)),
            ((140, 20), (100, 40, 140, 80)),
            ((60, 140), (60, 80, 100, 120)),
            ((140, 140), (100, 80, 140, 120)),
        ]:
            dialog.shape([(100, 80), end])
            self.assertEqual(dialog.mask.getbbox(), expected)
        dialog.shape([(0, 0), (160, 160)])
        self.assertEqual(dialog.mask.getbbox(), (0, 0, 160, 160))
        dialog.choose(3)
        dialog.shape([(20, 60), (200, 120)])
        self.assertEqual(dialog.mask.getbbox(), (20, 60, 201, 121))
        dialog.close()

    def test_mask_tools(self):
        from wj5666619.ui.widgets.mask_editor import MaskEditor

        im = Image.new("RGBA", (128, 128), "red")
        dialog = MaskEditor(self.e, im)
        dialog.choose(3)
        dialog.shape([(20, 20), (108, 108)])
        self.assertEqual(dialog.mask.getpixel((64, 64)), 255)
        self.assertEqual(dialog.mask.getpixel((0, 0)), 0)
        dialog.choose(1)
        dialog.stroke((60, 64), (70, 64))
        dialog.commit_stroke()
        self.assertEqual(dialog.mask.getpixel((64, 64)), 0)
        dialog.undo()
        self.assertEqual(dialog.mask.getpixel((64, 64)), 255)
        dialog.redo()
        self.assertEqual(dialog.mask.getpixel((64, 64)), 0)
        dialog.choose(0)
        dialog.stroke((64, 64), (64, 64))
        dialog.commit_stroke()
        self.assertEqual(dialog.mask.getpixel((64, 64)), 255)
        dialog.choose(5)
        dialog.mode.setCurrentIndex(2)
        dialog.shape([(30, 30), (98, 30), (64, 100)])
        self.assertEqual(dialog.mask.getpixel((64, 64)), 0)
        dialog.mode.setCurrentIndex(1)
        dialog.choose(4)
        dialog.shape([(30, 30), (98, 30), (64, 100)])
        self.assertEqual(dialog.mask.getpixel((64, 64)), 255)
        dialog.mode.setCurrentIndex(3)
        dialog.choose(2)
        dialog.feather.setValue(4)
        dialog.shape([(64, 20), (108, 108)])
        self.assertTrue(0 < dialog.mask.getpixel((64, 64)) < 255)
        dialog.reject()
        self.assertIsNone(self.e.current)

    def test_mask_roundtrip(self):
        e = self.e
        im = Image.new("RGBA", (160, 160), "red")
        e.assign(im)
        mask = Image.new("L", im.size, 0)
        mask.paste(255, (40, 40, 120, 120))
        e.set_matte(mask)
        e.assign(Image.new("RGBA", im.size, "blue"))
        self.assertEqual(e.frame().getpixel((0, 0))[3], 0)
        self.assertEqual(e.frame().getpixel((80, 80)), (0, 0, 255, 255))
        e.fields["matte_enabled"].setChecked(False)
        self.assertEqual(e.frame().getpixel((0, 0))[3], 255)
        e.fields["matte_enabled"].setChecked(True)
        path = self.root / "masked.neko"
        save_bundle(path, e.doc, e.assets, e.frame())
        e.dirty = False
        e.load(path)
        self.assertEqual(e.frame().getpixel((0, 0))[3], 0)
        e.start(self.root / "masked.png")
        self.wait()
        with Image.open(self.root / "masked.png") as out:
            self.assertEqual(out.getpixel((0, 0))[3], 0)
        e.set_matte(None)
        self.assertEqual(e.frame().getpixel((0, 0))[3], 255)
        self.assertEqual(len(e.assets), 1)

    def test_shortcuts_and_targets(self):
        from PySide6.QtCore import Qt, QPoint
        from PySide6.QtTest import QTest
        from unittest.mock import patch

        e = self.e
        e.add_blank_layer()
        f = self.root / "image.png"
        Image.new("RGBA", (160, 160), "red").save(f)
        with patch(
            "wj5666619.ui.widgets.template_editor.QFileDialog.getOpenFileName",
            return_value=(str(f), ""),
        ):
            e.add_image()
        self.assertEqual(e.layers.count(), 2)
        e.layers.setFocus()

        def key(k):
            QTest.keyClick(e.layers, k, Qt.ControlModifier)

        key(Qt.Key_Z)
        self.assertEqual(e.layers.count(), 1)
        key(Qt.Key_Y)
        self.assertEqual(e.layers.count(), 2)
        alpha = Image.new("L", (160, 160), 0)
        alpha.paste(255, (50, 50, 110, 110))
        e.set_matte(alpha)
        key(Qt.Key_Z)
        self.assertFalse(e.current["matte"])
        key(Qt.Key_Y)
        self.assertTrue(e.current["matte"])

        def click(x):
            QTest.mouseClick(e.layers.viewport(), Qt.LeftButton, pos=QPoint(x, 26))

        click(63)
        self.assertFalse(e.current["coupled"])
        click(88)
        self.assertTrue(e.mask_target)
        e.fields["mx"].setValue(10)
        e.fields["ms"].setValue(50)
        click(16)
        self.assertFalse(e.mask_target)
        e.fields["x"].setValue(95)
        e.fields["scale"].setValue(125)
        self.assertEqual(e.current["x"] + e.current["mx"], 90)
        self.assertEqual(e.current["ms"], 50)
        click(63)
        self.assertTrue(e.current["coupled"])
        e.fields["x"].setValue(105)
        e.fields["scale"].setValue(250)
        self.assertEqual(e.current["ms"], 100)
        path = self.root / "linked.neko"
        save_bundle(path, e.doc, e.assets, e.frame())
        e.dirty = False
        e.load(path)
        self.assertTrue(e.current["coupled"])
        self.assertEqual(e.current["ms"], 100)

    def test_compare_pressed(self):
        from wj5666619.ui.pages.cutout_page import CutoutPage
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        page = CutoutPage(lambda: None)
        self.addCleanup(page.close)
        page.show()
        path = self.root / "cut.png"
        Image.new("RGBA", (80, 80), "red").save(path)
        self.assertTrue(page.add_images([str(path)]))
        page.active.mask.paste(0, (0, 0, 40, 40))
        page.render()

        def alpha():
            return page.active.item.pixmap().toImage().pixelColor(20, 20).alpha()

        self.assertEqual(alpha(), 0)
        QTest.mousePress(page.compare_button, Qt.LeftButton)
        self.assertEqual(alpha(), 255)
        QTest.mouseRelease(page.compare_button, Qt.LeftButton)
        self.assertEqual(alpha(), 0)
        self.assertEqual(page.active.mask.getpixel((20, 20)), 0)

    def test_draft_roundtrip(self):
        e = self.e
        e.confirm = lambda: True
        e.create()
        e.assign(Image.new("RGBA", (64, 64), "green"))
        draft = self.root / "draft.neko"
        e.draft_path = lambda: str(draft)
        self.assertFalse(e.has_draft())
        e.save_draft()
        self.assertTrue(draft.is_file())
        # 重置成空白后能从草稿恢复
        e.reset(blank_document(GUIDE), {})
        self.assertEqual(e.doc["layers"], [])
        self.assertTrue(e.restore_draft())
        self.assertEqual(len(e.doc["layers"]), 1)
        e.clear_draft()
        self.assertFalse(e.has_draft())

    def test_background(self):
        e = self.e
        e.fixed_kind = ART
        e.create()
        e.assign(Image.new("RGBA", (200, 300), "red"))
        e.fields["fps"].setValue(10)
        e.fields["seconds"].setValue(2)
        video = self.root / "背景.mp4"
        subprocess.run(
            [
                ffmpeg_path(),
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=1280x720:rate=10:duration=1",
                str(video),
            ],
            check=True,
            **NW
        )
        e.set_bg(str(video))
        self.wait()
        self.assertEqual(len(e.proxy), 20)
        e.home.setChecked(True)
        e.seek.setValue(500)
        e.grab()
        for ext in ("png", "gif"):
            e.start(self.root / ("素材." + ext))
            self.wait()
            for name, w in [("主图", 506), ("侧图", 100)]:
                with Image.open(self.root / ("素材_" + name + "." + ext)) as im:
                    self.assertEqual(im.size, (w, 464))
                    if ext == "gif":
                        self.assertEqual(im.n_frames, 20)
                        im.seek(19)
                    im.load()

    def test_opaque(self):
        e = self.e
        e.fixed_kind = FEATURE
        e.create()
        self.assertEqual(e.doc["layers"], [])
        e.fields["height"].setValue(300)
        e.fields["seconds"].setValue(1)
        e.fields["transparent"].setChecked(False)
        e.assign(Image.new("RGBA", (30, 30), "blue"))
        e.assign(Image.new("RGBA", (10, 10), "red"))
        e.start(self.root / "out.gif")
        self.wait()
        with Image.open(self.root / "out.gif") as im:
            self.assertEqual(im.size, (630, 300))
            im.seek(14)
            im.load()
            self.assertEqual(
                im.convert("RGBA").getchannel("A").getextrema(), (255, 255)
            )

    def test_gif_upload(self):
        """模板创作可上传 GIF 动图：拆帧雪碧图 + 图层 gif 时长，渲染随时间切换。"""
        from unittest.mock import patch
        e = self.e
        e.create()
        e.duration_mode.setCurrentIndex(0)  # Explicit auto timing in the editor
        # 造一个两帧 GIF：红 / 蓝，每帧 200ms
        frames = [
            Image.new("P", (32, 32)),
            Image.new("P", (32, 32)),
        ]
        frames[0].putpalette([255, 0, 0] + [0] * (768 - 3))
        frames[1].putpalette([0, 0, 255] + [0] * (768 - 3))
        gif_path = self.root / "anim.gif"
        frames[0].save(
            gif_path, save_all=True, append_images=[frames[1]], duration=200, loop=0
        )
        with patch(
            "wj5666619.ui.widgets.template_editor.QFileDialog.getOpenFileName",
            return_value=(str(gif_path), ""),
        ):
            e.add_image()
        layer = e.doc["layers"][-1]
        self.assertEqual(layer["gif"], [200, 200])
        # assets 中的图是横向雪碧图：宽 = 单帧宽 × 帧数
        img = e.assets[layer["asset"]]
        self.assertEqual((img.width, img.height), (64, 32))
        # 按真实时间取帧：auto 时长 = GIF 周期 0.4s（不再钳到 1s，也不再是 5s）
        # t=0 → 0ms 红帧；t=0.75 → 300ms 蓝帧
        from wj5666619.media.image.template import effective_seconds
        self.assertAlmostEqual(effective_seconds(e.doc), 0.4, places=2)
        sc = e.scene
        f0 = sc.frame(0.0).getpixel((sc.d["w"] // 2, sc.d["h"] // 2))[:3]
        f1 = sc.frame(0.75).getpixel((sc.d["w"] // 2, sc.d["h"] // 2))[:3]
        self.assertEqual(f0, (255, 0, 0))
        self.assertEqual(f1, (0, 0, 255))

    def test_slot_marker_and_kind_guard(self):
        """v6：slot 勾选 → 图层标题带 ● 且顶部提示条显示；非本展柜模板导入被拦。"""
        import json, zipfile
        from unittest.mock import patch
        from wj5666619.media.image.template import ART, preset
        e = self.e
        e.create()
        e.add_blank_layer()
        # 手动添加的空白层可以替换
        e.add_image_file_path = None
        l = e.doc["layers"][0]
        self.assertTrue(l["slot"])  # preset 的「替换图片」层是可替换素材
        # 新增一个文字层（slot 默认 False）验证高亮开关
        e.add(text="hi")
        new_l = e.doc["layers"][-1]
        self.assertFalse(new_l["slot"])
        e.layers.setCurrentRow(0)
        e.fields["slot"].setChecked(True)
        self.assertTrue(e.current["slot"])
        self.assertTrue(e.caption(e.current).startswith("● "))
        self.assertTrue(e.slot_hint.isVisible())
        e.fields["slot"].setChecked(False)
        self.assertFalse(e.caption(e.current).startswith("● "))

        # 拖入/导入别的展柜模板：弹窗确认后走 open_kind 回调；未开放展柜则提示
        captured = {}
        e.open_kind = lambda kind, doc, assets: captured.update(kind=kind)
        warns = []
        e.warn = lambda error: warns.append(str(error))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "art.neko"
            save_bundle(p, preset(ART, "自由创作"), {}, Image.new("RGBA", (630, 720)))
            e.dirty = False
            e.load(str(p))
        self.assertEqual(e.fixed_kind, ART)
        self.assertTrue(e.use_mode)
        # 指南展柜模板（同展柜）可直接加载
        with tempfile.TemporaryDirectory() as tmp:
            from wj5666619.media.image.template import GUIDE
            p = Path(tmp) / "guide.neko"
            save_bundle(p, preset(GUIDE, "无"), {}, Image.new("RGBA", (160, 160)))
            e.dirty = False
            e.load(str(p))
        self.assertEqual(e.doc["kind"], e.fixed_kind)

    def test_export_fps_matches_source_gif(self):
        """导入 GIF 后输出帧率同步为原图帧率：10fps、21帧×100ms → 导出也是 21 帧 100ms。"""
        from unittest.mock import patch
        from wj5666619.jobs.template_job import TemplateJob
        e = self.e
        e.create()
        e.duration_mode.setCurrentIndex(0)  # Explicit auto timing in the editor
        # 造 21 帧 × 100ms 的 GIF（10fps）
        frames = []
        for i in range(21):
            f = Image.new("P", (16, 16))
            f.putpalette([(i * 11) % 256, 64, 200] + [0] * (768 - 3))
            frames.append(f)
        gif_path = self.root / "src10.gif"
        frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=100, loop=0)
        with patch(
            "wj5666619.ui.widgets.template_editor.QFileDialog.getOpenFileName",
            return_value=(str(gif_path), ""),
        ):
            e.add_image()
        self.assertEqual(e.doc["fps"], 10)  # 原图 10fps → 输出 FPS 同步为 10
        self.assertEqual(e.fields["fps"].value(), 10)
        out = self.root / "out.gif"
        TemplateJob(e.doc, dict(e.assets), e.bg, e.video, out, 256).execute()
        import io
        raw = out.read_bytes()
        fixed = raw[:-1] + bytes([0x3B]) if raw[-1:] == bytes([0x21]) else raw
        im = Image.open(io.BytesIO(fixed))
        n = im.n_frames
        ds = []
        for i in range(n):
            im.seek(i)
            ds.append(im.info.get("duration"))
        self.assertEqual(n, 21)
        self.assertEqual(set(ds), {100})
        self.assertEqual(sum(ds), 2100)

    def test_center_snap_guides(self):
        """拖动画布上的图层靠近画布中线时吸附居中（竖直/水平/两轴都居中）并显示辅助线。"""
        from PySide6.QtCore import QPointF, Qt, QEvent
        from PySide6.QtGui import QMouseEvent, QPointingDevice
        e = self.e
        e.create()
        e.add_blank_layer()
        c = e.canvas
        c.repaint()
        self.app.processEvents()
        k, w, h = c.k, e.doc["w"], e.doc["h"]

        def drag_to(sx, sy, tx, ty):
            e.doc["layers"][0]["x"] = sx
            e.doc["layers"][0]["y"] = sy
            e.select(0)
            c.repaint()
            self.app.processEvents()
            p = QPointF(c.x + sx * k, c.y + sy * k)
            c.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress, p, p, Qt.LeftButton, Qt.LeftButton, Qt.NoModifier, QPointingDevice.primaryPointingDevice()))
            t = QPointF(c.x + tx * k, c.y + ty * k)
            c.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, t, t, Qt.NoButton, Qt.LeftButton, Qt.NoModifier, QPointingDevice.primaryPointingDevice()))
            return e.doc["layers"][0]["x"], e.doc["layers"][0]["y"], c.snap

        # 靠近竖直中线（x）、远离水平中线（y）
        x, y, snap = drag_to(10, 10, w // 2 - 1, 10)
        self.assertEqual((x, y, snap), (w // 2, 10, (True, False)))
        # 靠近水平中线（y）
        x, y, snap = drag_to(10, 10, 10, h // 2 - 1)
        self.assertEqual((x, y, snap), (10, h // 2, (False, True)))
        # 两轴都靠近 → 画布正中心
        x, y, snap = drag_to(10, 10, w // 2, h // 2)
        self.assertEqual((x, y, snap), (w // 2, h // 2, (True, True)))
        # 远离中线不吸附
        x, y, snap = drag_to(10, 10, 12, 12)
        self.assertEqual((x, y, snap), (12, 12, (False, False)))
        # 松手清除吸附线
        q = QPointF(c.x, c.y)
        c.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, q, q, Qt.LeftButton, Qt.NoButton, Qt.NoModifier, QPointingDevice.primaryPointingDevice()))
        self.assertEqual(c.snap, (False, False))

    def test_layer_menu_reorder_and_view_zoom(self):
        """B 档：图层右键排序（上移/置顶/置底）、显隐/锁定切换、Ctrl+滚轮视图缩放。"""
        from PySide6.QtCore import Qt, QPoint
        from PySide6.QtGui import QWheelEvent

        e = self.e
        e.create()
        e.add_blank_layer()
        e.add_blank_layer()
        e.add_blank_layer()
        for i, l in enumerate(e.items):
            l["name"] = f"L{i}"
        e.refresh()
        refs = list(e.items)

        # 当前层下移一行
        e.layers.setCurrentRow(0)
        e.layer_move_down()
        self.assertIs(e.items[0], refs[1])
        self.assertIs(e.items[1], refs[0])
        # 置顶
        e.layer_bring_front()
        self.assertIs(e.items[0], refs[0])
        # 置底
        e.layer_send_back()
        self.assertIs(e.items[-1], refs[0])

        # 显隐 / 锁定切换
        e.layers.setCurrentRow(0)
        e.layer_toggle_visible()
        self.assertFalse(e.current["visible"])
        e.layer_toggle_locked()
        self.assertTrue(e.current["locked"])

        # 视图缩放：Ctrl+滚轮改变倍率，普通滚轮不动倍率，Ctrl+0 复位
        c = e.canvas
        c.repaint()
        self.app.processEvents()

        def wheel(ctrl, dy):
            p = c.rect().center()
            ev = QWheelEvent(
                p, p, QPoint(), QPoint(0, dy), Qt.NoButton,
                Qt.ControlModifier if ctrl else Qt.NoModifier,
                Qt.NoScrollPhase, False,
            )
            c.wheelEvent(ev)

        wheel(True, 120)
        self.assertGreater(c.view_zoom, 1.0)
        wheel(False, 120)
        z = c.view_zoom
        wheel(False, -120)
        self.assertAlmostEqual(c.view_zoom, z, places=3)
        e.reset_view_zoom()
        self.assertEqual(c.view_zoom, 1.0)

    def test_template_ui_rework(self):
        """模板类型下拉、模板库下拉、裁剪按钮、眼睛显隐、提示条位置。"""
        from unittest.mock import patch
        from PySide6.QtWidgets import QMessageBox
        from PySide6.QtCore import Qt, QPoint
        from PySide6.QtTest import QTest
        e = self.e
        # 模板类型下拉三项，未开放展柜提示「开发中，敬请期待」
        self.assertEqual(
            [e.kind_box.itemText(i) for i in range(e.kind_box.count())],
            e.kinds(),
        )
        shown = []
        with patch.object(QMessageBox, "information", lambda *a, **k: shown.append(a)):
            e.kind_box.setCurrentIndex(1)
        self.assertFalse(shown)
        self.assertEqual(e.doc["kind"], FEATURE)
        e.kind_box.setCurrentIndex(0)
        self.assertEqual(e.kind_box.currentIndex(), 0)

        # 模板库：类型下拉 + Neko_tpl 模板列表 + 打开
        self.assertEqual(
            [e.preset_kind.itemText(i) for i in range(e.preset_kind.count())],
            ["指南展柜", "精选艺术作品展柜", "艺术作品展柜"],
        )
        self.assertGreaterEqual(e.preset_box.count(), 2)
        self.assertIn("唱片旋转", [e.preset_box.itemText(i) for i in range(e.preset_box.count())])

        # 重做按钮已换成裁剪按钮
        self.assertFalse(hasattr(e, "redo_button"))
        self.assertEqual(e.crop_button.text(), "裁剪")

        # 提示条在「可替换素材」勾选框下方（右属性面板的基础 tab 内）
        form = e.tabs.widget(0).widget().layout()
        found = []
        for row_i in range(form.rowCount()):
            item = form.itemAt(row_i, form.ItemRole.SpanningRole)
            if item and item.widget() is e.slot_hint:
                found.append(row_i)
        self.assertTrue(found, "slot_hint 应位于基础 tab 的「可替换素材」下方")
        slot_row = e.tabs.widget(0).widget().layout().getWidgetPosition(e.fields["slot"])[0]
        # slot 下面新增了 槽位名称/槽位类型/替换后时长 三行，提示条位于它们之后
        self.assertGreaterEqual(found[0], slot_row + 1)

        # 眼睛显隐：点击行右侧切换 visible
        e.create()
        e.add_blank_layer()
        item = e.layers.item(0)
        rect = e.layers.visualItemRect(item)
        pt = QPoint(rect.x() + rect.width() - 16, rect.center().y())
        before = e.doc["layers"][-1]["visible"]
        QTest.mouseClick(e.layers.viewport(), Qt.LeftButton, pos=pt)
        self.assertNotEqual(e.doc["layers"][-1]["visible"], before)

    def test_crop_layer_static_and_gif(self):
        """裁剪按钮：静态图与 GIF 雪碧图都能裁剪（GIF 保持帧数与每帧尺寸）。"""
        from unittest.mock import patch
        from PIL import Image
        from wj5666619.ui.widgets.crop_editor import CropDialog
        from wj5666619.ui.widgets.template_editor import TemplateEditor

        e = self.e
        e.create()
        # 静态图裁剪
        im = Image.new("RGBA", (100, 80), (255, 0, 0, 255))
        for x in range(50, 100):
            for y in range(40, 80):
                im.putpixel((x, y), (0, 0, 255, 255))
        e.add_picture(im, [], "测试图")
        e.select(e.layers.currentRow())

        class FakeDlg:
            is_gif = False
            selection = (50, 40, 100, 80)
            def __init__(self, *a, **k): pass
            def exec(self): return True
            def apply(self): return Image.new("RGBA", (50, 40), (0, 0, 255, 255))
            def deleteLater(self): pass

        with patch("wj5666619.ui.widgets.template_editor.CropDialog", FakeDlg):
            e.crop_layer()
        self.assertEqual(e.assets[e.current["asset"]].size, (50, 40))

        # GIF 雪碧图直接测裁剪对话框
        sprite = Image.new("RGBA", (40, 10), (0, 0, 0, 0))
        for i in range(2):
            for y in range(10):
                for x in range(20):
                    sprite.putpixel((i * 20 + x, y), (255, 0, 0, 255) if x < 10 else (0, 0, 255, 255))
        dlg = CropDialog(e, sprite, 20, [100, 100])
        dlg.selection = (10, 0, 20, 10)
        dlg._fill_spins()
        dlg.canvas.selection = dlg.selection
        out = dlg.apply()
        self.assertEqual(out.size, (20, 10))  # 2帧 × 每帧 10 宽
        self.assertEqual(out.getpixel((0, 0))[:3], (0, 0, 255))
        self.assertEqual(out.getpixel((10, 0))[:3], (0, 0, 255))
        dlg.close()

    def test_export_template_backup(self):
        """导出模板到桌面/艺术作品/模板并静默备份到 data/template/Neko_tpl。"""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        e = self.e
        e.create()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            exp_dir = tmp / "模板"; exp_dir.mkdir(parents=True)
            export_path = exp_dir / "我的模板.neko"
            store = tmp / "Neko_tpl"
            with patch("wj5666619.ui.widgets.template_editor.template_export_dir", lambda: str(exp_dir)), \
                 patch("wj5666619.ui.widgets.template_editor.template_store_dir", lambda: str(store)), \
                 patch("wj5666619.ui.widgets.template_editor.QFileDialog.getSaveFileName", return_value=(str(export_path), "")):
                e.save(True)
            self.assertTrue(export_path.exists())
            self.assertTrue((store / "我的模板.neko").exists())

    def test_effect_panel_and_use_mode(self):
        """P4/P5：特效卡片面板、槽位字段、使用态替换清单。"""
        e = self.e
        e.show(); self.app.processEvents()
        e.add_blank_layer()
        # 特效卡片与注册表数量一致
        from wj5666619.media.image.effects import EFFECTS
        self.assertEqual(len(e.effect_panel.cards), len(EFFECTS))
        # 点击加特效
        e._add_effect("glow")
        self.assertTrue(any(x["type"] == "glow" for x in e.doc["layers"][0]["effects"]))
        # 特效顺序可调、可删
        e._add_effect("rotate")
        types = [x["type"] for x in e.doc["layers"][0]["effects"]]
        self.assertIn("rotate", types)
        # 槽位字段
        e._add_effect("float")
        self.assertEqual(e.fields.get("slot_type") is not None, True)
        self.assertEqual(e.fields.get("slot_fit") is not None, True)
        # 使用态
        e.set_use_mode(True)
        self.assertTrue(e.use_bar.isVisible())
        self.assertIn("使用模板", e.use_hint.text())
        e.toggle_use_mode()
        self.assertFalse(e.use_bar.isVisible())

    def test_export_duration_follows_gif(self):
        """导出时长按最长 GIF（1.9s 类的结果），不再被拉成 5 秒。"""
        import io
        from unittest.mock import patch
        from wj5666619.jobs.template_job import TemplateJob
        from wj5666619.media.image.template import effective_seconds
        e = self.e
        e.create()
        e.duration_mode.setCurrentIndex(0)  # Explicit auto timing in the editor
        frames = []
        for i in range(10):
            f = Image.new("P", (16, 16))
            f.putpalette([(i * 20) % 256, 40, 120] + [0] * (768 - 3))
            frames.append(f)
        gif_path = self.root / "dur.gif"
        frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=50, loop=0)
        with patch("wj5666619.ui.widgets.template_editor.QFileDialog.getOpenFileName", return_value=(str(gif_path), "")):
            e.add_image()
        self.assertAlmostEqual(effective_seconds(e.doc), 0.5, places=2)
        out = self.root / "d.gif"
        TemplateJob(e.doc, dict(e.assets), e.bg, e.video, out, 256).execute()
        raw = out.read_bytes()
        fixed = raw[:-1] + bytes([0x3B]) if raw[-1:] == bytes([0x21]) else raw
        im = Image.open(io.BytesIO(fixed))
        self.assertGreater(im.n_frames, 0)
        # 总时长应接近 0.5 秒（不是 5 秒）
        total = 0
        for i in range(im.n_frames):
            im.seek(i)
            total += im.info.get("duration", 0)
        self.assertLess(total, 1200)


    def test_fixed_slot_and_manual_duration(self):
        from wj5666619.media.image.template import effective_seconds
        e = self.e
        e.duration_mode.setCurrentIndex(0)  # Explicit auto timing in the editor
        e.assign(Image.new("RGBA", (190,10)), [100]*19)
        e.fields["slot_fit"].setCurrentIndex(1)
        e.assign(Image.new("RGBA", (400,10)), [100]*40)
        self.assertEqual(effective_seconds(e.doc), 1.9)
        e.fields["slot_fit"].setCurrentIndex(0)
        e.fields["seconds"].setValue(0.3)
        e.assign(Image.new("RGBA", (400,10)), [100]*40)
        self.assertEqual(effective_seconds(e.doc), 0.3)

    def test_particle_overlay_and_duration_label(self):
        e = self.e
        e.duration_mode.setCurrentIndex(0)  # Explicit auto timing in the editor
        e.assign(Image.new("RGBA", (160,160), "red"))
        e._add_effect("rotate")
        e.effect_panel._param(0, "speed", 8.0)
        self.assertIn("8.00", e.duration_info.text())
        e.effect_panel.cards["snow"].click()
        self.assertEqual(len(e.doc["layers"]), 2)
        self.assertFalse(e.current["slot"])
        counts = {color: n for n, color in e.scene.frame(0).getcolors()}
        self.assertGreater(counts[(255, 0, 0, 255)], 10000)

    def test_empty_studio_and_transparent_layer(self):
        from PySide6.QtWidgets import QPushButton
        e = self.e
        buttons = {b.text(): b for b in e.tools.findChildren(QPushButton)}
        self.assertNotIn("＋ 粒子", buttons)
        for kind in (0, 1, 2):
            e.kind_box.setCurrentIndex(kind)
            self.assertEqual(e.layers.count(), 0)
            self.assertIsNone(e.current)
            self.assertIsNone(e.frame().getbbox())
        buttons["＋ 图层"].click()
        self.assertEqual(len(e.items), 1)
        self.assertTrue(e.current["slot"])
        self.assertIsNone(e.frame().getbbox())
        e.history.step(-1)
        self.assertIsNone(e.current)
        e.effect_panel.cards["snow"].click()
        self.assertEqual(len(e.items), 1)
        self.assertEqual(e.current["effects"][0]["type"], "snow")

    def test_center_hole_real_dialog_and_export(self):
        import io
        from wj5666619.ui.widgets.mask_editor import MaskEditor
        e = self.e
        e.add_picture(Image.new("RGBA", (160,160), "red"), [], "test")
        def punch():
            dlg = self.app.activeModalWidget()
            if isinstance(dlg, MaskEditor):
                dlg.hole_size.setValue(80)
                dlg.hole_button.click()
                dlg.hole_size.setValue(32)
                dlg.apply()
        QTimer.singleShot(0, punch)
        e.edit_mask()
        self.assertTrue(e.current["matte"])
        for scale in (1, 4):
            frame = e.frame(scale)
            self.assertEqual(frame.getpixel((80*scale,80*scale))[3], 0)
            self.assertEqual(frame.getpixel((100*scale,80*scale))[3], 255)
        path = self.root / "hole.neko"
        save_bundle(path,e.doc,e.assets,e.frame())
        e.dirty = False
        e.load(path)
        for ext in ("png","gif"):
            dst = self.root / ("hole."+ext)
            e.start(dst)
            self.wait()
            raw = dst.read_bytes()
            with Image.open(io.BytesIO(raw[:-1]+b";" if ext=="gif" else raw)) as im:
                rgba = im.convert("RGBA")
                self.assertEqual(rgba.getpixel((80,80))[3],0)
                self.assertEqual(rgba.getpixel((100,80))[3],255)

    def test_mask_magnetic_center(self):
        from wj5666619.ui.widgets.mask_editor import MaskEditor
        from PySide6.QtCore import Qt
        dlg = MaskEditor(self.e,Image.new("RGBA",(160,160),"red"))
        dlg.show()
        self.app.processEvents()
        dlg.choose(6)
        dlg.mode.setCurrentIndex(2)
        c = dlg.canvas
        c.points = [(61,61)]
        c.snap_shape((101,101),Qt.AltModifier)
        self.assertEqual(c.guides,(False,False))
        c.snap_shape((101,101),Qt.NoModifier)
        self.assertEqual(c.guides,(True,True))
        c.points.append((101,101))
        c.finish()
        from PIL import ImageOps
        self.assertEqual(ImageOps.invert(dlg.mask).getbbox(), (60,60,100,100))
        dlg.close()

    def test_slot_at_hit_test(self):
        """图层命中：中心/矩形内命中，画布外不命中；旋转 45° 后角点落菱形外；固定底图跳过。"""
        from PySide6.QtCore import QPointF
        e = self.e
        e.create()
        e.add_blank_layer()
        c = e.canvas
        e.select(0)
        k = c.k
        l = e.doc["layers"][0]
        l["angle"] = 0
        l["x"] = e.doc["w"] // 2
        l["y"] = e.doc["h"] // 2
        c.repaint()
        self.app.processEvents()

        def hit(px, py):
            return c._slot_at(QPointF(c.x + px * k, c.y + py * k))

        self.assertIs(hit(l["x"], l["y"]), l)
        self.assertIs(hit(l["x"] - 2, l["y"]), l)
        self.assertIsNone(hit(-1, l["y"]))

        l["angle"] = 45
        c.repaint()
        self.app.processEvents()
        self.assertIsNone(hit(2, 2))
        self.assertIs(hit(l["x"], l["y"]), l)

        l["asset"] = "assets/base/xx"
        self.assertIsNone(hit(l["x"], l["y"]))

    def test_set_export_import(self):
        """套装打包/导入：多选模板打 .neko-set，导入后回到本地模板库。"""
        from unittest.mock import patch
        from wj5666619.media.image.template import preset
        e = self.e
        src = self.root / "src"
        src.mkdir()
        paths = []
        for i, d in enumerate((preset(ART, "主"), preset(GUIDE, "指南"))):
            p = src / f"t{i}.neko"
            save_bundle(p, d, {}, Image.new("RGBA", (d["w"], d["h"]), "navy"))
            paths.append(str(p))
        out = self.root / "套装.neko-set"
        with patch(
            "wj5666619.ui.widgets.template_editor.QFileDialog.getOpenFileNames",
            return_value=(paths, ""),
        ), patch(
            "wj5666619.ui.widgets.template_editor.QFileDialog.getSaveFileName",
            return_value=(str(out), ""),
        ):
            e.export_set()
        self.assertTrue(out.is_file())
        manifest, _folder = read_set(out)
        self.assertEqual(manifest["count"], 2)

        store = self.root / "store"
        with patch(
            "wj5666619.ui.widgets.template_editor.QFileDialog.getOpenFileName",
            return_value=(str(out), ""),
        ), patch(
            "wj5666619.ui.widgets.template_editor.template_store_dir",
            lambda: str(store),
        ):
            e.import_set()
        self.assertEqual(len(list(store.glob("*.neko"))), 2)

    def test_prune_releases_orphan_crop_originals(self):
        """prune 同步清理裁剪前原图副本的孤儿条目；图层删光后不再驻留整张原图。"""
        from unittest.mock import patch
        from PIL import Image
        e = self.e
        e.create()
        im = Image.new("RGBA", (100, 80), (255, 0, 0, 255))
        e.add_picture(im, [], "测试图")
        e.select(e.layers.currentRow())

        class FakeDlg:
            is_gif = False
            selection = (50, 40, 100, 80)

            def __init__(self, *a, **k):
                pass

            def exec(self):
                return True

            def apply(self):
                return Image.new("RGBA", (50, 40), (0, 0, 255, 255))

            def deleteLater(self):
                pass

        with patch("wj5666619.ui.widgets.template_editor.CropDialog", FakeDlg):
            e.crop_layer()

        # 裁剪后：原图副本条目必须都指向当前仍被引用的素材，无孤儿副本
        self.assertTrue(set(e._crop_originals) <= set(e.assets))
        # 逐图层删除后：裁剪原图副本应被清空，不再持有整张原图
        while e.layers.count():
            e.remove()
        self.assertEqual(e._crop_originals, {})

