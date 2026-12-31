from pathlib import Path
import tempfile
import unittest
import zipfile
import json
from PIL import Image
from wj5666619.media.image.template import (
    preset,
    save_bundle,
    load_bundle,
    ART,
    FEATURE,
    GUIDE,
    NAMES,
    GUIDES,
    validate,
)
from wj5666619.media.image.scene import Scene, background, slices
from wj5666619.jobs.template_job import TemplateJob
from wj5666619.media.image.gif import gif_size_frames_safe


class Templates(unittest.TestCase):
    def test_roundtrip(self):
        pic = Image.linear_gradient("L").convert("RGBA")
        for kind, names in [(GUIDE, GUIDES), (ART, NAMES), (FEATURE, NAMES)]:
            for name in names:
                with self.subTest(
                    name=name, kind=kind
                ), tempfile.TemporaryDirectory() as tmp:
                    d = preset(kind, name)
                    key = "assets/sample.png"
                    d["layers"][0]["asset"] = key
                    assets = {key: pic}
                    original = Scene(d, assets).frame(0.125)
                    path = Path(tmp) / "test.neko"
                    save_bundle(path, d, assets, original)
                    new, images = load_bundle(path)
                    self.assertEqual(d, new)
                    self.assertEqual(
                        original.tobytes(), Scene(new, images).frame(0.125).tobytes()
                    )

    def test_crop(self):
        bg = Image.new("RGBA", (1920, 1080))
        bg.putpixel((495, 256), (255, 0, 0, 255))
        bg.putpixel((1010, 256), (0, 255, 0, 255))
        doc = preset(ART, NAMES[0])
        im = background(bg, (doc["w"], 824))
        self.assertEqual(
            [im.getpixel((x, 0))[:3] for _, x, _ in slices(doc)],
            [(255, 0, 0), (0, 255, 0)],
        )

    def test_untrusted(self):
        d = preset(GUIDE, "无")
        d["layers"][0]["asset"] = "../bad.png"
        with self.assertRaises(ValueError):
            validate(d)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.neko"
            save_bundle(p, preset(GUIDE, "无"), {}, Image.new("RGB", (5, 5)))
            with zipfile.ZipFile(p, "a") as z:
                z.writestr("../bad", "no")
            with self.assertRaises(ValueError):
                load_bundle(p)

    def test_legacy_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "old.neko"
            d = preset(ART, "动态文字")
            d["format_version"] = 1
            d["layers"][0]["typeface"] = 2
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("template.json", json.dumps(d))
            doc, _ = load_bundle(path)
            self.assertEqual(doc["format_version"], 7)
            self.assertEqual(doc["layers"][0]["typeface"], "SimSun")

    def test_import_old_png_mask(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = preset(GUIDE, "无")
            d["format_version"] = 2
            item = d["layers"][0]
            item.pop("matte_enabled")
            item.update(mask=4, matte="assets/stencil.png")
            path = Path(tmp) / "v2.neko"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("template.json", json.dumps(d))
                with z.open(item["matte"], "w") as f:
                    Image.new("RGBA", (160, 160), (255, 255, 255, 0)).save(f, "PNG")
            doc, assets = load_bundle(path)
            self.assertEqual(doc["layers"][0]["mask"], 0)
            self.assertTrue(doc["layers"][0]["matte_enabled"])
            self.assertEqual(Scene(doc, assets).frame(0).getpixel((80, 80))[3], 0)

    def test_export(self):
        for kind in (GUIDE, ART, FEATURE):
            with tempfile.TemporaryDirectory() as tmp:
                d = preset(kind, "唱片旋转" if kind == GUIDE else "飘雪", 128)
                d.update(fps=15, seconds=1, duration_mode="manual")
                d["layers"][0]["asset"] = "assets/sample.png"
                for _l in d["layers"]:
                    if _l.get("effects") and any(_e.get("type") == "rotate" for _e in _l["effects"]):
                        _l["effects"] = [{"type": "rotate", "params": {"speed": 1.0, "direction": 0}}]
                job = TemplateJob(
                    d,
                    {"assets/sample.png": Image.linear_gradient("L").convert("RGBA")},
                    None,
                    "",
                    Path(tmp) / "out.gif",
                )
                job.execute()
                sizes = []
                for path in Path(tmp).glob("*.gif"):
                    size, n = gif_size_frames_safe(str(path))
                    sizes.append(size[0])
                    self.assertEqual(n, 15)
                    with Image.open(path) as im:
                        delays = []
                        for i in range(n):
                            im.seek(i)
                            im.load()
                            delays.append(im.info["duration"])
                        self.assertEqual(sum(delays), 1000)
                self.assertEqual(sorted(sizes), sorted(b - a for _, a, b in slices(d)))


    def test_gif_sprite_scene(self):
        # 构造一个 3 帧横向雪碧图：每帧 32x32，颜色分别为红/绿/蓝；时长 100/200/300ms
        sprite = Image.new("RGBA", (96, 32))
        for i, color in enumerate([(255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)]):
            sprite.paste(Image.new("RGBA", (32, 32), color), (i * 32, 0))
        d = preset(GUIDE, "无")
        d["duration_mode"] = "manual"  # 手动时长 5 秒，验证按真实时间轴取帧
        d["seconds"] = 5.0
        l = d["layers"][0]
        l.update(asset="assets/gif.png", x=80, y=80, w=32, h=32, scale=100, contain=True, mask=0)
        l["gif"] = [100, 200, 300]
        assets = {"assets/gif.png": sprite}

        # 按真实时间轴取帧：t(0..1) × seconds(5) × 1000 得毫秒，再在 GIF 600ms 周期里循环
        # t=0.05 → 250ms（100-300 绿帧）；t=0.2 → 1000%600=400ms（300-600 蓝帧）；t=0.6 → 0ms 红帧
        sc = Scene(d, assets)
        self.assertEqual(sc.frame(0.05).getpixel((80, 80))[:3], (0, 255, 0))
        self.assertEqual(sc.frame(0.2).getpixel((80, 80))[:3], (0, 0, 255))
        self.assertEqual(sc.frame(0.6).getpixel((80, 80))[:3], (255, 0, 0))
        # 归一化 t 在 0..1 循环：t=1.0（5000ms）→ 5000%600=200ms 绿帧；
        # t=0.84（4200ms）→ 4200%600=0ms 红帧
        self.assertEqual(sc.frame(1.0).getpixel((80, 80))[:3], (0, 255, 0))
        self.assertEqual(sc.frame(0.84).getpixel((80, 80))[:3], (255, 0, 0))

    def test_duration_auto(self):
        # auto 模式时长贴合 GIF 周期：GIF 周期 1.9s → 有效时长就是 1.9s（原速播完一遍）
        from wj5666619.media.image.template import effective_seconds
        d = preset(GUIDE, "无")
        d["duration_mode"] = "auto"
        d["layers"][0]["gif"] = [100] * 19  # 19 帧 × 100ms = 1900ms
        self.assertAlmostEqual(effective_seconds(d), 1.9, places=2)
        # 多个 GIF 时取**最长**那个（不再取最小公倍数）：1.9s + 0.3s → 1.9s
        d["layers"].append(dict(d["layers"][0]))
        d["layers"][1]["gif"] = [100] * 3  # 300ms
        self.assertAlmostEqual(effective_seconds(d), 1.9, places=2)
        # 无 GIF → 默认 2.0 秒
        d["layers"][0]["gif"] = []
        d["layers"][1]["gif"] = []
        self.assertEqual(effective_seconds(d), 2.0)
        # 手动模式按 doc["seconds"]
        d["duration_mode"] = "manual"
        d["seconds"] = 3.3
        self.assertAlmostEqual(effective_seconds(d), 3.3, places=2)

    def test_gif_roundtrip(self):
        # GIF 素材打进 .neko 再读回，帧时长保留、渲染一致
        sprite = Image.new("RGBA", (64, 32))
        sprite.paste(Image.new("RGBA", (32, 32), (255, 0, 0, 255)), (0, 0))
        sprite.paste(Image.new("RGBA", (32, 32), (0, 0, 255, 255)), (32, 0))
        d = preset(GUIDE, "无")
        l = d["layers"][0]
        l.update(asset="assets/g.png", x=80, y=80, w=32, h=32, contain=True, mask=0)
        l["gif"] = [100, 100]
        assets = {"assets/g.png": sprite}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "g.neko"
            save_bundle(path, d, assets, Image.new("RGBA", (160, 160)))
            new_d, new_assets = load_bundle(path)
            self.assertEqual(new_d["layers"][0]["gif"], [100, 100])
            self.assertEqual(new_d["format_version"], 7)
            self.assertEqual(
                Scene(new_d, new_assets).frame(0.75).getpixel((80, 80))[:3], (0, 0, 255)
            )

    def test_gif_invalid(self):
        # gif 字段非法时应被 validate 拒绝
        d = preset(GUIDE, "无")
        d["layers"][0]["gif"] = [100, -5]
        with self.assertRaises(ValueError):
            validate(d)
        d2 = preset(GUIDE, "无")
        d2["layers"][0]["gif"] = "notalist"
        with self.assertRaises(ValueError):
            validate(d2)

    def test_guide_square_relaxed(self):
        # 指南展柜放开为 A×A 对称正方形：256×256 通过，非正方形被拒
        d = preset(GUIDE, "无")
        d["w"] = d["h"] = 256
        validate(d)
        bad = preset(GUIDE, "无")
        bad["w"], bad["h"] = 256, 160
        with self.assertRaises(ValueError):
            validate(bad)

    def test_v6_fields(self):
        # v6：duration_mode 校验 + slot 默认 False + 旧 v5 模板升级兼容
        from wj5666619.media.image.template import layer
        d = preset(GUIDE, "无")
        self.assertEqual(d["format_version"], 7)
        self.assertEqual(d["duration_mode"], "auto")
        self.assertEqual(layer("x", 1, 1, 0, 0)["slot"], False)
        d["duration_mode"] = "bogus"
        with self.assertRaises(ValueError):
            validate(d)
        # v5 旧模板（int seconds、无 duration_mode）load 后补成 float + manual
        d5 = preset(GUIDE, "无")
        d5["format_version"] = 5
        d5["seconds"] = 5
        d5.pop("duration_mode")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "v5.neko"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("template.json", json.dumps(d5))
            doc, _ = load_bundle(path)
            self.assertEqual(doc["format_version"], 7)
            self.assertIsInstance(doc["seconds"], float)
            self.assertEqual(doc["duration_mode"], "manual")


if __name__ == "__main__":
    unittest.main()


class TemplatesV7(unittest.TestCase):
    """v7：最长 GIF 时长规则 + 特效列表 + 旧 fx 迁移。"""

    def test_effective_seconds_longest_gif(self):
        from wj5666619.media.image.template import effective_seconds, effective_fps
        d = preset(GUIDE, "无")
        d["layers"][0]["gif"] = [30] * 20 + [40] * 37  # 57 帧 2080ms
        self.assertAlmostEqual(effective_seconds(d), 2.08, places=2)
        self.assertEqual(effective_fps(d), 27)
        # 两个 GIF 取最长
        d["layers"].append(dict(d["layers"][0]))
        d["layers"][1]["gif"] = [50] * 10  # 500ms
        self.assertAlmostEqual(effective_seconds(d), 2.08, places=2)
        # 隐藏的 GIF 不参与
        d["layers"][0]["visible"] = False
        self.assertAlmostEqual(effective_seconds(d), 0.5, places=2)
        # 没有可见 GIF → 默认 2.0
        d["layers"][1]["visible"] = False
        self.assertEqual(effective_seconds(d), 2.0)
        # manual 用 seconds
        d["duration_mode"] = "manual"
        d["seconds"] = 1.9
        self.assertEqual(effective_seconds(d), 1.9)

    def test_effects_validate_and_roundtrip(self):
        d = preset(GUIDE, "无")
        d["layers"][0]["effects"] = [
            {"type": "rotate", "params": {"speed": 2.0, "direction": 1}},
            {"type": "glow", "params": {"strength": 50.0, "radius": 8.0, "color": "#ff0000"}},
        ]
        validate(d)
        # 未知特效 / 超数量 被拒
        bad = preset(GUIDE, "无")
        bad["layers"][0]["effects"] = [{"type": "nope", "params": {}}]
        with self.assertRaises(ValueError):
            validate(bad)
        bad2 = preset(GUIDE, "无")
        bad2["layers"][0]["effects"] = [{"type": "rotate", "params": {"speed": 1.0, "direction": 0}}] * 13
        with self.assertRaises(ValueError):
            validate(bad2)

    def test_v6_fx_migrated_to_effects(self):
        """v6 老模板（fx=[0,4] + amount/glow）load 后转成 effects，渲染行为近似保留。"""
        with tempfile.TemporaryDirectory() as tmp:
            d = preset(GUIDE, "无")
            d["format_version"] = 6
            l = d["layers"][0]
            l["fx"] = [0, 4]
            l["amount"] = 5
            l["cycles"] = 2
            l["glow"] = 14
            l["particles"] = 1
            # 去掉 v7 新增字段模拟旧模板
            for k in ("effects", "slot_name", "slot_type", "slot_fit"):
                l.pop(k)
            path = Path(tmp) / "v6.neko"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("template.json", json.dumps(d))
            doc, _ = load_bundle(path)
            types = [e["type"] for e in doc["layers"][0]["effects"]]
            self.assertIn("rotate", types)
            self.assertIn("breath", types)
            self.assertIn("snow", types)
            self.assertIn("glow", types)
            self.assertEqual(doc["format_version"], 7)

    def test_effect_order_matters(self):
        """特效顺序：先平移后缩放 与 先缩放后平移，位置不同。"""
        from wj5666619.media.image.scene import Scene
        sprite = Image.new("RGBA", (32, 32), (255, 255, 255, 255))
        d1 = preset(GUIDE, "无")
        d1["layers"][0].update(asset="assets/a.png", w=20, h=20, scale=100, effects=[
            {"type": "sway", "params": {"amplitude": 20.0, "speed": 2.0}},
            {"type": "breath", "params": {"amplitude": 50.0, "speed": 2.0}},
        ])
        d2 = preset(GUIDE, "无")
        d2["layers"][0].update(asset="assets/a.png", w=20, h=20, scale=100, effects=[
            {"type": "breath", "params": {"amplitude": 50.0, "speed": 2.0}},
            {"type": "sway", "params": {"amplitude": 20.0, "speed": 2.0}},
        ])
        s1 = Scene(d1, {"assets/a.png": sprite}).frame(0.3)
        s2 = Scene(d2, {"assets/a.png": sprite}).frame(0.3)
        # 先摇摆再呼吸 与 先呼吸再摇摆：旋转后的缩放中心不同 → bbox 不同
        self.assertNotEqual(s1.getbbox(), s2.getbbox())


class TemplatesV7Duration(unittest.TestCase):
    """方案A：特效周期改为「秒」，有效时长 = max(最长 GIF, 最慢特效的完成时间)。"""

    def test_static_with_slow_rotate_extends_duration(self):
        from wj5666619.media.image.template import effective_seconds, effect_seconds
        d = preset(GUIDE, "无")
        # 默认 2 秒（无 GIF 无特效）
        self.assertEqual(effective_seconds(d), 2.0)
        # 旋转 8 秒转一圈 → 总时长变 8 秒（转得完）
        d["layers"][0]["effects"] = [{"type": "rotate", "params": {"speed": 8.0, "direction": 0}}]
        self.assertAlmostEqual(effective_seconds(d), 8.0, places=2)
        # 旋转 0.5 秒 → 时长仍取 max(2.0 默认, 0.5) = 2.0
        d["layers"][0]["effects"] = [{"type": "rotate", "params": {"speed": 0.5, "direction": 0}}]
        self.assertAlmostEqual(effective_seconds(d), 2.0, places=2)
        # GIF 1.9s + 旋转 8s → 以素材 1.9s 为准
        d["layers"][0]["gif"] = [100] * 19
        d["layers"][0]["effects"] = [{"type": "rotate", "params": {"speed": 8.0, "direction": 0}}]
        self.assertAlmostEqual(effective_seconds(d), 1.9, places=2)
        # GIF 8s + 旋转 2s → 8s（取大者）
        d["layers"][0]["gif"] = [100] * 80
        d["layers"][0]["effects"] = [{"type": "rotate", "params": {"speed": 2.0, "direction": 0}}]
        self.assertAlmostEqual(effective_seconds(d), 8.0, places=2)
        # 手动覆盖优先级最高
        d["duration_mode"] = "manual"
        d["seconds"] = 3.0
        self.assertEqual(effective_seconds(d), 3.0)

    def test_effect_seconds_table(self):
        from wj5666619.media.image.template import effect_seconds
        self.assertEqual(effect_seconds({"type": "rotate", "params": {"speed": 7.0}}), 7.0)
        self.assertEqual(effect_seconds({"type": "breath", "params": {"speed": 1.5}}), 1.5)
        self.assertEqual(effect_seconds({"type": "fadein", "params": {"duration": 30.0, "delay": 10.0}}), 0.4)
        self.assertEqual(effect_seconds({"type": "glow", "params": {"strength": 40.0}}), 0.0)


class TemplateTimingRegression(unittest.TestCase):
    def test_actual_frame_ids_and_delays(self):
        import io
        from wj5666619.media.image.template import effective_fps
        for delays in ([100]*19, [30,30,40]*19, [20,180]*5, [30,40]*27):
            with self.subTest(count=len(delays)), tempfile.TemporaryDirectory() as tmp:
                d = preset(GUIDE, "无")
                key = "assets/a.png"
                d["layers"][0].update(asset=key, gif=delays)
                d["fps"] = effective_fps(d)
                sprite = Image.new("RGBA", (16*len(delays), 16))
                for i in range(len(delays)):
                    sprite.paste((i+1, 100, 40, 255), (16*i, 0, 16*i+16, 16))
                out = Path(tmp) / "result.gif"
                TemplateJob(d, {key:sprite}, None, "", out).execute()
                with Image.open(io.BytesIO(out.read_bytes()[:-1]+b";")) as im:
                    self.assertEqual(im.n_frames, len(delays))
                    for i, delay in enumerate(delays):
                        im.seek(i)
                        self.assertEqual(im.info["duration"], delay)
                        self.assertEqual(im.convert("RGB").getpixel((80,80))[0], i+1)

    def test_wide_sprite_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = preset(GUIDE, "无")
            key = "assets/a.png"
            d["layers"][0].update(asset=key, gif=[50]*120)
            path = Path(tmp) / "wide.neko"
            sprite = Image.new("RGBA", (160*120, 160), "red")
            save_bundle(path, d, {key:sprite}, Image.new("RGBA", (160,160)))
            doc, assets = load_bundle(path)
            self.assertEqual(doc, d)
            self.assertEqual(assets[key].size, sprite.size)

    def test_mixed_clock(self):
        from wj5666619.jobs.template_job import animation_schedule
        d = preset(GUIDE, "唱片旋转")
        d["layers"][0]["gif"] = [30,30,40]*19
        schedule = animation_schedule(d, 8, 30)
        self.assertEqual(sum(ms for _, ms in schedule), 8000)
        self.assertGreaterEqual(min(ms for _, ms in schedule), 20)
