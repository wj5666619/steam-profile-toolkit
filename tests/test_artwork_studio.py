import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from PIL import Image
from wj5666619.jobs.template_job import TemplateJob
from wj5666619.media.geometry import calc_specs
from wj5666619.media.image.crop import crop_one
from wj5666619.media.image.artwork import artwork_base, settings
from wj5666619.media.image.template import ART, FEATURE, GUIDE, load_bundle, save_bundle
from wj5666619.ui.widgets.template_editor import TemplateEditor


class ArtworkStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def studio(self, kind):
        e = TemplateEditor(lambda: None, lambda: None, kind)
        self.addCleanup(e.close)
        e.show()
        self.app.processEvents()
        return e

    def test_crop_parity(self):
        for size, height in [((1920,1200),944),((1920,1080),824),((512,512),950),((1600,2400),2000)]:
            src = Image.linear_gradient("L").resize(size).convert("RGBA")
            for x in range(0,src.width,11):
                src.paste("red",(x,0,x+1,src.height))
            main, side, featured = [crop_one(src,*s[2:]) for s in calc_specs(*size)[:3]]
            self.assertEqual(artwork_base(FEATURE,src).tobytes(),featured.tobytes())
            panel = artwork_base(ART,src)
            self.assertEqual(panel.size,(615,height))
            self.assertEqual(panel.tobytes(),artwork_base(ART,main,side).tobytes())
            self.assertEqual(panel.crop((515,0,615,height)).tobytes(),side.tobytes())
            self.assertEqual(panel.crop((0,0,506,height)).tobytes(),main.tobytes())

    def test_tracks(self):
        e = self.studio(FEATURE)
        self.assertEqual((e.doc["w"],e.doc["h"]),(630,944))
        self.assertFalse(e.track_area.isVisible())
        e.add_blank_layer()
        e._add_effect("rotate")
        e.track_toggle.click()
        self.app.processEvents()
        t = e.tracks
        self.assertEqual(len(t.rows),2)
        QTest.mouseClick(t,Qt.LeftButton,pos=QPoint(t.LEFT+t.span()//2,60))
        self.app.processEvents()
        self.assertEqual(e.tabs.currentIndex(),3)
        self.assertAlmostEqual(e.seek.value(),500,delta=6)
        e.fields["visible"].setChecked(False)
        self.assertEqual(t.rows,[])


    def test_work_duration_and_independent_effects(self):
        from wj5666619.ui.widgets.effect_panel import ParamRow
        from wj5666619.media.image.animation import effect_track, clip_frame
        e = self.studio(GUIDE)
        self.assertEqual(e.doc["duration_mode"], "manual")
        self.assertEqual(e.tracks.seconds, 2.)
        e.add_picture(Image.new("RGBA",(32,32),"red"), [], "static")
        e._add_effect("rotate")
        e.tabs.setCurrentIndex(3)
        self.app.processEvents()
        panel = e.effect_panel
        row = next(w for w in panel.findChildren(ParamRow) if w.key == "speed" and w.isVisible())
        row.spin.setValue(5.7)
        self.assertIn("2.000", panel.timing_hint.text())
        panel.match.click()
        e.add_picture(Image.new("RGBA",(32,16),"#ffaa0055"), [1100,1000], "light")
        self.assertEqual(e.tracks.seconds,5.7)
        self.assertEqual(e.tracks.rows[-1][4],5.7)
        self.assertEqual(clip_frame(e.current["gif"],4.3/5.7,5.7),0)
        self.assertIn("1.50",e.duration_info.text())
        e.match_clip.click()
        self.assertEqual(e.tracks.seconds,2.1)
        e.history.step(-1)
        self.assertEqual(e.tracks.seconds,5.7)
        e.duration_box.setValue(6.)
        e.focus_layer(e.items[-1])
        panel.fit.click()
        self.assertAlmostEqual(e.tracks.rows[-1][4],5.7)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"timing.neko"
            save_bundle(path,e.doc,e.assets,e.scene.frame(0))
            doc, assets = load_bundle(path)
            track = effect_track(doc["layers"][0]["effects"][0],doc["seconds"])
            self.assertAlmostEqual(track.at(.5).phase,3/5.7)
        panel.fit.click()
        self.assertEqual(e.tracks.rows[-1][4],6.)
        e.set_use_mode(True)
        self.assertTrue(e.duration_box.isHidden())

    def test_drag_work_endpoint(self):
        e = self.studio(GUIDE)
        e.add_blank_layer()
        e.track_toggle.click()
        self.app.processEvents()
        t = e.tracks
        x = t.LEFT+t.span()
        target = QPoint(x+round(t.span()/4),29)
        QTest.mousePress(t,Qt.LeftButton,pos=QPoint(x,29))
        QTest.mouseMove(t,target)
        QTest.mouseRelease(t,Qt.LeftButton,pos=target)
        self.assertAlmostEqual(t.seconds,2.5,delta=.02)
        e.history.step(-1)
        self.assertEqual(t.seconds,2.)




    def test_art_pair_in_use_mode(self):
        from unittest.mock import patch
        from wj5666619.media.image.template import preset
        from PySide6.QtWidgets import QPushButton
        e = self.studio(GUIDE)
        with tempfile.TemporaryDirectory() as tmp:
            main, side = Path(tmp)/"main.png", Path(tmp)/"side.png"
            Image.new("RGBA",(506,824),"red").save(main)
            Image.new("RGBA",(100,824),"blue").save(side)
            target = Path(tmp)/"pair.neko"
            save_bundle(target,preset(ART,"无",944),{},Image.new("RGBA",(20,20)))
            e.load(target)
            self.assertTrue(e.use_mode and e.base_btn.isVisible() and e.base_btn.isEnabled())
            btn = next(b for b in e.use_bar.findChildren(QPushButton) if b.text()=="载入底图")
            with patch("wj5666619.ui.widgets.template_editor.choose_mode",return_value="steam"), patch("wj5666619.ui.widgets.template_editor.QFileDialog.getOpenFileName",
                       side_effect=[(str(main),""),(str(side),"")]):
                btn.click()
            self.assertTrue(e.use_mode)
            self.assertEqual((e.doc["w"],e.doc["h"]),(615,824))
            img = e.assets[e.current["asset"]]
            self.assertEqual(img.getpixel((514,0))[3],0)
            self.assertEqual(img.getpixel((515,0)),(0,0,255,255))
            e.history.step(-1)
            self.assertEqual(e.doc["h"],944)

    def test_effect_accordion(self):
        e = self.studio(FEATURE)
        e.add_blank_layer()
        panel = e.effect_panel
        card = next(c for c in panel.cards.values() if c.text()=="抖动")
        for _ in range(6):
            card.click()
        effects = e.current["effects"]
        last = effects[-1]
        self.assertIs(panel.active,last)
        self.assertEqual(panel.list_box.count(),6)
        panel._move(5,-1)
        self.assertIs(effects[4],last)
        panel._toggle(4)
        self.assertIsNone(panel.active)
        panel.reveal(2)
        self.assertIs(panel.active,effects[2])
        panel._remove(2)
        self.assertEqual(panel.list_box.count(),5)

    def test_video_layer_roundtrip(self):
        import subprocess
        from wj5666619.media.ffmpeg.locate import ffmpeg_path
        from wj5666619.common.proc import NW
        with tempfile.TemporaryDirectory() as tmp:
            for ext in ("mp4","webm"):
                e = self.studio(FEATURE)
                source = Path(tmp)/("clip."+ext)
                subprocess.run([ffmpeg_path(),"-v","error","-f","lavfi","-i",
                                "testsrc2=size=160x90:rate=15:duration=1",str(source)],check=True,**NW)
                e.add_image_file(str(source))
                self.assertEqual(sum(e.current["gif"]),1000)
                target = Path(tmp)/"clip.neko"
                save_bundle(target,e.doc,e.assets,e.scene.frame(0))
                d,assets = load_bundle(target)
                e.reset(d,assets)
                self.assertEqual(e.tracks.seconds, 2.)
                self.assertEqual(e.scene.frame(0).tobytes(),e.scene.frame(.5).tobytes())
                self.assertNotEqual(e.scene.frame(0).tobytes(),e.scene.frame(.25).tobytes())

    def test_effect_palette_remains_clickable(self):
        e = self.studio(FEATURE)
        e.resize(1200,560)
        e.add_blank_layer()
        target = e.current
        panel = e.effect_panel
        for name in ("抖动","浮动","横移","描边","摇摆","淡入","闪烁","故障","波浪",
                     "阴影","旋转","发光","樱花","飘雪"):
            e.focus_layer(target)
            e.tabs.setCurrentIndex(3)
            self.app.processEvents()
            self.app.processEvents()
            self.assertEqual(panel.palette_scroll.verticalScrollBar().maximum(),0)
            button = next(b for b in panel.cards.values() if b.text()==name)
            pos = button.mapTo(panel,button.rect().center())
            self.assertIs(panel.childAt(pos),button)
            self.assertTrue(button.isEnabled())
            QTest.mouseClick(button,Qt.LeftButton)
        self.assertEqual(len(target["effects"]),12)
        self.assertEqual(len(e.items),3)

    def test_adjust_replacement_without_moving_base(self):
        from PySide6.QtGui import QWheelEvent
        from wj5666619.ui.widgets.template_use import fixed_base
        from wj5666619.media.image.template import preset
        e = self.studio(FEATURE)
        e.resize(1200,800)
        e.reset(preset(FEATURE,"无",824),{})
        e.set_use_mode(True)
        e._apply_base(Image.new("RGBA",(630,824),"blue"))
        base = e.current
        c = e.canvas
        self.app.processEvents()
        center = c.rect().center()

        def drag(delta):
            QTest.mousePress(c,Qt.LeftButton,pos=center)
            QTest.mouseMove(c,center+delta)
            QTest.mouseRelease(c,Qt.LeftButton,pos=center+delta)

        def wheel(mod):
            event = QWheelEvent(center,c.mapToGlobal(center),QPoint(),QPoint(0,120),
                                Qt.NoButton,mod,Qt.NoScrollPhase,False)
            self.app.sendEvent(c,event)

        drag(QPoint(38,45))
        wheel(Qt.NoModifier)
        wheel(Qt.ShiftModifier)
        self.assertEqual((base["x"],base["y"],base["scale"],base["angle"]),(315,412,100,0))
        e.set_use_mode(False)
        e.add(name="前景",w=200,h=230,locked=True)
        front = e.current
        e.set_use_mode(True)
        e.focus_layer(front)
        e.assign(Image.new("RGBA",(200,230),"red"),[])
        self.app.processEvents()
        self.assertEqual(len(e.use_bar.adjusters),1)
        drag(QPoint(38,45))
        self.assertGreater(front["x"],315)
        self.assertGreater(front["y"],412)
        wheel(Qt.NoModifier)
        wheel(Qt.ShiftModifier)
        self.assertEqual((front["scale"],front["angle"]),(105,1))
        self.assertEqual((base["x"],base["y"],base["scale"],base["angle"]),(315,412,100,0))
        fields = e.use_bar.adjusters[0][2]
        self.assertEqual(fields["scale"].value(),105)
        fields["angle"].setValue(23)
        self.assertEqual(front["angle"],23)
        e.history.step(-1)
        self.assertNotEqual(e.current["angle"],23)
        e.history.step(1)
        self.assertEqual(e.current["angle"],23)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"tuned.neko"
            save_bundle(path,e.doc,e.assets,e.scene.frame(0))
            doc,assets = load_bundle(path)
            self.assertTrue(fixed_base(doc["layers"][0]))
            self.assertEqual(doc["layers"][1]["angle"],23)

    def test_matching_cut_as_adjustable_material(self):
        from wj5666619.media.image.template import preset
        e = self.studio(FEATURE)
        e.reset(preset(FEATURE,"无",944),{})
        e.set_use_mode(True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"cut.png"
            Image.new("RGB",(630,824),"red").save(path)
            e._fill_slot(e.current,str(path))
            self.assertEqual(e.doc["h"],944)
            self.assertEqual(len(e.use_bar.adjusters),1)
            e.use_bar.adjusters[0][2]["scale"].setValue(90)
            self.assertEqual(e.current["scale"],90)

    def test_custom_background_framing(self):
        from wj5666619.ui.widgets.background_crop import BackgroundCrop
        from wj5666619.ui.widgets.template_use import custom_base
        from wj5666619.media.image.template import preset
        from PySide6.QtGui import QWheelEvent
        from unittest.mock import patch
        e = self.studio(ART)
        e.resize(1200,800)
        e.reset(preset(ART,"无",944),{})
        e.set_use_mode(True)
        im = Image.new("RGBA",(506,200),"orange")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"short.png"
            im.save(path)
            dlg = BackgroundCrop(e,ART,im,944)
            self.assertEqual(dlg.frame(),(615,944))
            with patch("wj5666619.ui.widgets.background_crop.QFileDialog.getOpenFileName",return_value=(str(path),"")):
                dlg.reference()
                self.assertEqual(dlg.frame(),(615,200))
                with patch("wj5666619.ui.widgets.template_editor.choose_mode",return_value="custom"):
                    with patch.object(BackgroundCrop,"exec",return_value=0):
                        e._choose_base()
                        self.assertFalse(e.assets)
                    with patch.object(BackgroundCrop,"exec",return_value=1):
                        e._choose_base()
            self.app.processEvents()
            b = e.current
            self.assertTrue(custom_base(b))
            self.assertEqual(e.doc["h"],944)
            c = e.canvas
            pos = c.rect().center()
            self.app.sendEvent(c,QWheelEvent(pos,c.mapToGlobal(pos),QPoint(),QPoint(0,120),
                               Qt.NoButton,Qt.NoModifier,Qt.NoScrollPhase,False))
            self.assertEqual(b["zoom"],105)
            QTest.mousePress(c,Qt.LeftButton,pos=pos)
            QTest.mouseMove(c,pos+QPoint(90,0))
            QTest.mouseRelease(c,Qt.LeftButton,pos=pos+QPoint(90,0))
            self.assertLess(b["ox"],0)
            e.use_bar.adjusters[0][2]["zoom"].setValue(170)
            self.assertEqual(b["zoom"],170)
            e.history.step(-1)
            self.assertEqual(e.current["zoom"],105)
            bundle = Path(tmp)/"crop.neko"
            save_bundle(bundle,e.doc,e.assets,e.scene.frame(0))
            doc,assets = load_bundle(bundle)
            base = doc["layers"][0]
            self.assertTrue(custom_base(base))
            self.assertEqual(assets[base["asset"]].size,im.size)
            e._apply_base(Image.new("RGBA",(615,824),"blue"))
            self.assertEqual(len(e.items),1)
            self.assertFalse(custom_base(e.current))

    def test_follow_clip_and_optional_returns(self):
        from PySide6.QtWidgets import QComboBox
        from wj5666619.media.image.template import preset, effective_seconds
        from wj5666619.media.image.effects import add
        e = self.studio(FEATURE)
        d = preset(FEATURE,"无",320)
        d.update(duration_mode="manual", seconds=2.0)
        d["layers"][0].update(slot_fit="fixed",effects=add([],"rotate",{"speed":8.0,"direction":0}))
        e.reset(d,{})
        e.set_use_mode(True)
        sprite = Image.new("RGBA",(52*8,8))
        for i in range(52):
            sprite.paste((i*4,80,100,255),(i*8,0,i*8+8,8))
        e.assign(sprite,[100]*52)
        self.assertEqual(effective_seconds(e.doc),5.2)
        self.assertEqual(e.tracks.rows[-1][4],5.2)
        choice = e.use_bar.findChild(QComboBox)
        choice.setCurrentIndex(1)
        self.assertEqual(effective_seconds(e.playback_doc()),10.2)
        self.assertEqual(e.scene.gif_source(e.scene.d["layers"][0],sprite,5.2/10.2).getpixel((0,0))[0],200)
        choice.setCurrentIndex(2)
        self.assertEqual(effective_seconds(e.playback_doc()),5.4)
        self.assertEqual(e.scene.gif_source(e.scene.d["layers"][0],sprite,5.28/5.4).getpixel((0,0))[0],102)
        choice.setCurrentIndex(0)
        self.assertEqual(effective_seconds(e.playback_doc()),5.2)
        self.assertEqual(len(e.current["gif"]),52)

    def test_loop_boundaries_and_frame_rounding(self):
        from wj5666619.media.image.template import preset,loop_cycles
        from wj5666619.media.image.effects import add, EFFECTS
        from wj5666619.media.image.scene import Scene
        from wj5666619.jobs.template_job import animation_schedule
        self.assertEqual(loop_cycles(5,2),2)
        self.assertEqual(loop_cycles(5.2,2),3)
        d = preset(GUIDE,"无")
        key = "assets/loop.png"
        sprite = Image.new("RGBA",(4*78,4))
        for i in range(78):
            sprite.paste((i,80,100,255),(4*i,0,4*i+4,4))
        item = d["layers"][0]
        item.update(asset=key,gif=[67,66,67]*26)
        for name in EFFECTS:
            item["effects"] = add([],name)
            scene = Scene(d,{key:sprite})
            self.assertTrue(scene.frame(0).tobytes()==scene.frame(1).tobytes(),name)
        schedule = animation_schedule(d,5.2,15,True)
        self.assertEqual(sum(ms for _,ms in schedule),5200)
        frames = [scene.gif_source(item,sprite,t).getpixel((0,0))[0] for t,_ in schedule]
        self.assertEqual(list(dict.fromkeys(frames)),list(range(78)))
