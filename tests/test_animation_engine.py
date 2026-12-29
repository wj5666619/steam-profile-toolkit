"""Contract for every registered effect, including future additions."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

from PIL import Image
from PySide6.QtWidgets import QApplication
from wj5666619.media.image import effects_render as render
from wj5666619.media.image.animation import Track, effect_track, effect_seconds, is_particle
from wj5666619.media.image.effects import EFFECTS, add
from wj5666619.media.image.template import GUIDE, preset, validate
from wj5666619.media.image.scene import Scene
from wj5666619.ui.widgets.effect_panel import ParamRow


class EngineTests(unittest.TestCase):
    def test_registry_and_seek(self):
        self.assertEqual(set(EFFECTS),set(render.RENDERERS)|set(render.PARTICLES))
        self.assertFalse(set(render.RENDERERS)&set(render.PARTICLES))
        image = Image.new("RGBA",(160,160),"navy")
        image.paste("white",(18,23,68,70))
        for key,spec in EFFECTS.items():
            with self.subTest(key=key):
                self.assertEqual(is_particle(key),key in render.PARTICLES)
                self.assertIn(spec["timing"],("static","cycle","oscillate","random","particles","envelope"))
                doc = preset(GUIDE,"无")
                doc.update(duration_mode="manual",seconds=5.2)
                fx = add([],key)
                doc["layers"][0].update(asset="assets/a.png",effects=fx)
                validate(doc)
                track = effect_track(fx[0],5.2)
                if track.cycles:
                    self.assertAlmostEqual(track.period*track.cycles,5.2)
                    self.assertIn("speed",spec["default"])
                scene = Scene(doc,{"assets/a.png":image})
                first = scene.frame(.37).tobytes()
                self.assertTrue(scene.frame(0).tobytes()==scene.frame(1).tobytes())
                self.assertTrue(first==scene.frame(.37).tobytes())

    def test_shared_motion_primitives(self):
        clock = Track(5.,2)
        self.assertEqual([clock.at(t).ping_pong for t in (0,.125,.25,.375,.5)],[0,.5,1,.5,0])
        self.assertAlmostEqual(clock.at(.125).oscillation,1)
        self.assertIsNone(clock.at(0).random_step(17,16,.06))
        self.assertEqual(clock.at(.25).random_step(17,16).random(),clock.at(.75).random_step(17,16).random())
        self.assertEqual(list(clock.at(.25).particles(20)),list(clock.at(.75).particles(20)))
        envelope = effect_track(add([],"fadein")[0],5.2)
        self.assertEqual(envelope.at(0).envelope,0)
        self.assertEqual(envelope.at(.6).envelope,1)
        self.assertLess(envelope.at(.999).envelope,.01)

    def test_extension_needs_no_clock_changes(self):
        def drift(out, params, sample, factor):
            out.dx += params["distance"]*sample.ping_pong*factor
        spec = dict(timing="oscillate",default=dict(speed=2.,distance=10.))
        with patch.dict(EFFECTS,{"test_drift":spec}), patch.object(
            render,"RENDERERS",dict(render.RENDERERS,test_drift=drift)
        ):
            layer = {"effects":add([],"test_drift")}
            self.assertEqual(effect_seconds(layer["effects"][0]),2.)
            image = Image.new("RGBA",(32,32))
            self.assertAlmostEqual(render.apply(image,layer,.25,total=5).dx,10)
            self.assertEqual(render.apply(image,layer,1,total=5).dx,0)

    def test_speed_slider_compatibility(self):
        app = QApplication.instance() or QApplication([])
        row = ParamRow("speed","速度",("float",.5,20.,2.),2.)
        changes = []
        row.changed.connect(lambda k,v:changes.append((k,v)))
        row.slider.setValue(row.slider.minimum())
        row.slider.setValue(row.slider.maximum())
        self.assertEqual(changes,[("speed",20.),("speed",.5)])
        row.close()

    def test_blur_render(self):
        image = Image.new("RGBA", (64, 64), "navy")
        image.paste("white", (12, 12, 44, 44))
        clear = {"effects": add([], "blur", {"radius": 0.0})}
        self.assertEqual(render.apply(image, clear, .5).im.tobytes(), image.tobytes())
        blurred = {"effects": add([], "blur", {"radius": 6.0})}
        out = render.apply(image, blurred, .5).im
        self.assertEqual(out.size, image.size)
        self.assertEqual(out.mode, "RGBA")
        self.assertNotEqual(out.tobytes(), image.tobytes())

    def test_brightness_contrast_tint(self):
        image = Image.new("RGBA", (64, 64), "navy")
        image.paste("white", (12, 12, 44, 44))
        # 各滤镜默认/零强度不改动原图
        for kind, params in [("brightness", {"level": 100.0}),
                             ("contrast", {"level": 100.0}),
                             ("saturation", {"level": 100.0}),
                             ("sharpness", {"level": 100.0}),
                             ("vibrance", {"level": 100.0}),
                             ("temperature", {"level": 0.0}),
                             ("tint", {"strength": 0.0}),
                             ("grayscale", {"level": 0.0}),
                             ("invert", {"strength": 0.0}),
                             ("vignette", {"strength": 0.0})]:
            clear = {"effects": add([], kind, params)}
            self.assertEqual(render.apply(image, clear, .5).im.tobytes(), image.tobytes())
        # 生效后保持尺寸与 RGBA，且像素发生变化
        for kind, params in [("brightness", {"level": 160.0}),
                             ("contrast", {"level": 160.0}),
                             ("saturation", {"level": 160.0}),
                             ("sharpness", {"level": 160.0}),
                             ("vibrance", {"level": 160.0}),
                             ("temperature", {"level": 60.0}),
                             ("tint", {"strength": 60.0, "color": "#67d5ff"}),
                             ("grayscale", {"level": 100.0}),
                             ("invert", {"strength": 60.0}),
                             ("vignette", {"strength": 60.0}),
                             ("pixelate", {"size": 8.0})]:
            eff = {"effects": add([], kind, params)}
            out = render.apply(image, eff, .5).im
            self.assertEqual(out.size, image.size)
            self.assertEqual(out.mode, "RGBA")
            self.assertNotEqual(out.tobytes(), image.tobytes())

    def test_flip_mirror_alternates(self):
        im = Image.new("RGBA", (64, 64), "navy")
        im.paste("white", (0, 0, 24, 24))  # 白块在左上
        layer = {"effects": add([], "flip")}
        # 半周 oscillation 为负 → 镜像；另一侧不镜像
        flipped = render.apply(im, layer, .375, total=5).im
        normal = render.apply(im, layer, .125, total=5).im
        # 原图白块贴左缘；镜像后白块贴右缘
        self.assertNotEqual(im.tobytes(), flipped.tobytes())
        self.assertEqual(im.tobytes(), normal.tobytes())
        # 翻转结果尺寸/模式不变
        self.assertEqual(flipped.size, im.size)
        self.assertEqual(flipped.mode, "RGBA")

    def test_bubble_particles_draw(self):
        layer = {"w": 160, "h": 160, "x": 80, "y": 80,
                 "effects": add([], "bubble")}
        canvas = Image.new("RGBA", (160, 160), "navy")
        self.assertTrue(render.draw_particles(canvas, layer, .3, total=5))
        self.assertEqual(canvas.mode, "RGBA")
        self.assertEqual(canvas.size, (160, 160))
