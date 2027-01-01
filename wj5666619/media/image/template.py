"""Local portable templates. Only JSON and decoded raster assets cross the boundary."""

import io
import json
import os
import re
import tempfile
import zipfile
from pathlib import Path

# Keep the original import path available to template readers and editors.
from .animation import (effect_seconds, loop_cycles, effect_finish_seconds,  # noqa: F401
                        effective_seconds, effective_fps, timing_layer)  # noqa: F401

from PIL import Image, ImageOps, PngImagePlugin

from wj5666619.media.geometry import calc_specs

GUIDE, ART, FEATURE, FREE = KINDS = ("指南展柜", "艺术展柜", "精选艺术展柜", "自定义")
spec = calc_specs(1920, 1080)
RIGHT = spec[1][2] - spec[0][2]
WIDTHS = (160, RIGHT + 100, 630)
MASKS = ("矩形", "圆形", "圆环", "圆角")
MOTIONS = (
    "旋转",
    "摇摆",
    "浮动",
    "横移",
    "呼吸",
    "渐变",
    "闪烁",
    "滚动",
    "扫光",
    "打字",
)
NAMES = ("自由创作", "人物呼吸", "霓虹描边", "飘雪", "花瓣", "动态相框", "动态文字")
GUIDES = ("无", "唱片旋转", "CD播放")
MAX_PIXELS = 32000000


def layer(name, w, h, x, y, **changes):
    return dict(
        dict(
            name=name,
            w=w,
            h=h,
            x=x,
            y=y,
            scale=100,
            angle=0,
            opacity=100,
            zoom=100,
            ox=0,
            oy=0,
            mask=0,
            radius=12,
            stroke=0,
            glow=0,
            color="#67d5ff",
            visible=True,
            locked=False,
            # 可替换素材槽位：true 表示导入者可以在「使用模板」时替换这个图层的素材。
            # 新图层默认 false，由模板创作者主动勾选（见编辑器的「可替换素材」）。
            slot=False,
            slot_name="",
            slot_type="image",
            slot_fit="follow",
            # 特效配方：有序列表，每项 {type, params}；按顺序套用（见 effects.py）
            effects=[],
            asset="",
            matte="",
            matte_enabled=True,
            coupled=True,
            mx=0,
            my=0,
            ms=100,
            outline=0,
            outline_color="#101924",
            text="",
            font=48,
            typeface="Microsoft YaHei",
            contain=False,
            fx=[],
            cycles=1,
            amount=10,
            reverse=False,
            pivotX=50,
            pivotY=50,
            particles=0,
            density=42,
            speed=1,
            drift=30,
            link=False,
            # GIF 素材：空列表表示静态图；非空时是该条动画每帧的时长（毫秒），
            # 素材 PNG 为横向排列的帧雪碧图（宽 = 帧数 × 单帧宽）。
            gif=[],
        ),
        **changes
    )


def preset(kind, name, height=720, width=630):
    w = width if kind == FREE else WIDTHS[KINDS.index(kind)]
    h = w if kind == GUIDE else height
    x, y = w // 2, h // 2
    layers = [layer("替换图片", w, h, x, y, slot=True)]
    if name == "唱片旋转":
        # 唱片旋转：圆形唱片 + 旋转动效；不再带中心轴孔（mask=1 是纯圆形）
        layers = [
            layer("唱片图片", 160, 160, 80, 80, mask=1, slot=True,
                  effects=[{"type": "rotate", "params": {"speed": 1.0, "direction": 0}}])
        ]
    elif name == "CD播放":
        layers = [
            layer("唱片（默认使用封面）", 158, 158, 80, 80, mask=1, link=True, slot=True,
                  effects=[{"type": "rotate", "params": {"speed": 1.0, "direction": 0}}]),
            layer("专辑封面", 110, 160, 55, 80, stroke=1, color="#000000", slot=True),
        ]
    elif name in NAMES[1:3]:
        effs = [{"type": "breath", "params": {"amplitude": 4.0, "speed": 1.0}},
                {"type": "float", "params": {"amplitude": 4.0, "speed": 1.0}}] if name == NAMES[1] \
            else [{"type": "float", "params": {"amplitude": 4.0, "speed": 1.0}}]
        layers = [
            layer(
                "人物立绘",
                int(w * 0.85),
                int(h * 0.87),
                x,
                y,
                contain=True,
                slot=True,
                effects=effs + ([{"type": "glow", "params": {"strength": 45.0, "radius": 14.0, "color": "#67d5ff"}}] if name == NAMES[2] else []),
            )
        ]
    elif name in NAMES[3:5]:
        layers.append(
            layer(
                name,
                w,
                h,
                x,
                y,
                color="#ffffff" if name == "飘雪" else "#ffa8cf",
                effects=[{"type": "snow" if name == "飘雪" else "petal",
                          "params": {"count": 42.0, "speed": 1.0, "size": 12.0, "drift": 30.0,
                                     "color": "#ffffff" if name == "飘雪" else "#ffa8cf"}}],
            )
        )
    elif name == "动态相框":
        layers = [
            layer("照片", w - 48, h - 48, x, y, mask=3, stroke=7, slot=True,
                  effects=[{"type": "breath", "params": {"amplitude": 3.0, "speed": 1.0}}])
        ]
    elif name == "动态文字":
        layers = [
            layer("昵称", w, 120, x, y, text="SteamCanvas", font=60, slot=False,
                  effects=[{"type": "float", "params": {"amplitude": 4.0, "speed": 1.0}}])
        ]
    return dict(
        format_version=7,
        name=name,
        author="",
        kind=kind,
        w=w,
        h=h,
        seconds=2.0,
        duration_mode="auto",
        fps=25 if kind == GUIDE else 15,
        bg="#111c2a",
        transparent=True,
        layers=layers,
    )


def bio_preset(width=630, height=720):
    """简介排版模板：昵称 / 状态 / 简介 三行文字图层，纵向居中堆叠。

    纯数据结构，供后续模板库/导出包复用；不挂内置下拉（UI 接入随真机）。
    """
    w, h = width, height
    x = w // 2
    layers = [
        layer("昵称", int(w * 0.86), 110, x, int(h * 0.30),
              text="SteamCanvas", font=60, color="#ffffff"),
        layer("状态", int(w * 0.86), 60, x, int(h * 0.52),
              text="在线 · 喜欢收集成就", font=30, color="#67d5ff"),
        layer("简介", int(w * 0.86), 90, x, int(h * 0.68),
              text="这里写一段简短的自我介绍", font=22, color="#b1c7da"),
    ]
    return dict(
        format_version=7,
        name="简介排版",
        author="",
        kind=FREE,
        w=w,
        h=h,
        seconds=2.0,
        duration_mode="auto",
        fps=15,
        bg="#111c2a",
        transparent=True,
        layers=layers,
    )


def read_picture(source, *, frames=1):
    with Image.open(source, formats=("PNG", "JPEG", "WEBP", "BMP", "GIF")) as im:
        if (im.width * im.height > MAX_PIXELS or im.width % frames
                or max(im.width // frames, im.height) > 16384):
            raise ValueError("单张图片过大，请缩小后导入")
        return ImageOps.exif_transpose(im).convert("RGBA")


def refs(doc):
    return {l[k] for l in doc["layers"] for k in ("asset", "matte") if l[k]}


def validate(d):
    def check(ok):
        if not ok:
            raise ValueError("模板格式错误或超出支持范围")

    def fields(obj, base):
        check(type(obj) == dict and obj.keys() == base.keys())
        for key, value in base.items():
            check(type(obj[key]) is type(value))
            if isinstance(value, str):
                check(len(obj[key]) <= 128)
            elif type(value) == int:
                check(abs(obj[key]) <= 4000)

    # 旧版（v2~v6）图层没有 effects/slot_name/slot_type/slot_fit，先补齐再校验；
    # 这样 validate 既能校验新版，也能校验未迁移的旧版文档。
    _FIX_LAYER_FIELDS = ("effects", "slot_name", "slot_type", "slot_fit")
    base_layer = layer("", 1, 1, 0, 0)
    for _l in d.get("layers", []):
        for _k in _FIX_LAYER_FIELDS:
            if _k not in _l:
                _l[_k] = base_layer[_k]

    fields(d, preset(GUIDE, "无"))
    check(d["format_version"] in (2, 3, 4, 5, 6, 7) and d["kind"] in KINDS)
    check(
        64 <= d["w"] <= 1600
        and 64 <= d["h"] <= 2000
        and 0.1 <= d["seconds"] <= 20.0
        and 5 <= d["fps"] <= 60
    )
    check(d["duration_mode"] in ("auto", "manual"))
    check(d["kind"] == FREE or d["w"] == WIDTHS[KINDS.index(d["kind"])]
          or (d["kind"] == GUIDE and d["w"] == d["h"]))
    check(d["kind"] != GUIDE or d["h"] == d["w"])
    check(len(d["layers"]) <= 32 and re.fullmatch("#[0-9a-fA-F]{6}", d["bg"]))
    for l in d["layers"]:
        fields(l, layer("", 1, 1, 0, 0))
        check(re.fullmatch("#[0-9a-fA-F]{6}", l["color"]))
        check(re.fullmatch("#[0-9a-fA-F]{6}", l["outline_color"]))
        check(0 <= l["outline"] <= 24 and 1 <= l["ms"] <= 1200)
        # 特效配方：v7 用 effects 列表；v6 及以下的旧 fx 字段在 load_bundle 里已迁移，
        # 这里按新格式统一校验（load_bundle 之后不会再有旧字段残留）
        from .effects import normalize_effects
        clean, errors = normalize_effects(l.get("effects", []))
        check(not errors)
        check(clean == l.get("effects", []))
        check(l.get("slot_type") in ("image", "text"))
        check(l.get("slot_fit") in ("follow", "fixed"))
        # GIF 素材帧时长：空列表=静态；非空时 1..400 帧，每帧 1..10000ms
        gif = l["gif"]
        check(
            isinstance(gif, list)
            and len(gif) <= 400
            and all(type(v) == int and 1 <= v <= 10000 for v in gif)
        )
        for k, a, b in [
            ("mask", 0, 4 if d["format_version"] == 2 else 3),
            ("w", 1, 2000),
            ("h", 1, 2000),
            ("scale", 5, 300),
            ("opacity", 0, 100),
            ("zoom", 100, 400),
            ("font", 8, 200),
            ("glow", 0, 32),
            ("particles", 0, 2),
            ("density", 1, 200),
            ("speed", 1, 8),
            ("cycles", 1, 10),
            ("radius", 1, 100),
            ("stroke", 0, 40),
            ("amount", 1, 100),
            ("angle", -360, 360),
            ("ox", -100, 100),
            ("oy", -100, 100),
            ("drift", -200, 200),
            ("pivotX", 0, 100),
            ("pivotY", 0, 100),
        ]:
            check(a <= l[k] <= b)
        check(l["w"] * l["h"] * l["scale"] ** 2 <= 60000000000)
    check(all(re.fullmatch("assets/[a-z0-9]{1,40}[.]png", s) for s in refs(d)))


def save_bundle(path, d, assets, preview):
    validate(d)
    if sum(assets[k].width * assets[k].height for k in refs(d)) > MAX_PIXELS:
        raise ValueError("模板素材总像素超过 3200 万")
    with tempfile.TemporaryDirectory(dir=Path(path).parent) as tmp:
        out = Path(tmp) / "pack"
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("template.json", json.dumps(d, ensure_ascii=False))
            for k in sorted(refs(d)):
                with z.open(k, "w") as f:
                    from .artwork import TAG, settings
                    meta = PngImagePlugin.PngInfo()
                    if settings(assets[k]):
                        meta.add_itxt(TAG, assets[k].info[TAG])
                    assets[k].save(f, "PNG", pnginfo=meta)
            with z.open("cover.png", "w") as f:
                preview.save(f, "PNG")
        os.replace(out, path)


def load_bundle(path):
    if Path(path).stat().st_size > 150 * 1024**2:
        raise ValueError("模板超过 150 MB")
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if (
            len(names) > 66
            or len(set(names)) != len(names)
            or sum(i.file_size for i in z.infolist()) > 150 * 1024**2
            or z.getinfo("template.json").file_size > 128000
        ):
            raise ValueError("模板文件数量或大小异常")
        d = json.loads(z.read("template.json"))
        if isinstance(d, dict) and d.get("format_version") == 1:
            for item in d["layers"]:
                old = item["typeface"]
                if type(old) != int or not 0 <= old <= 3:
                    raise ValueError("旧模板字体编号无效")
                item["typeface"] = ("Microsoft YaHei", "SimHei", "SimSun", "山海夏日")[
                    old
                ]
            d["format_version"] = 2
        if d.get("format_version") == 2:
            for item in d["layers"]:
                item["matte_enabled"] = True
        if d.get("format_version") in (2, 3):
            for item in d["layers"]:
                item.update(
                    coupled=True,
                    mx=0,
                    my=0,
                    ms=item["scale"],
                    outline=0,
                    outline_color="#101924",
                )
        # v5 新增 GIF 帧时长字段：旧模板补默认空列表（静态）
        if d.get("format_version") in (2, 3, 4):
            for item in d["layers"]:
                item.setdefault("gif", [])
        # v6：seconds 改为浮点 + 新增 duration_mode（旧模板一律按手动时长）
        if d.get("format_version") in (2, 3, 4, 5):
            d["seconds"] = float(d.get("seconds", 5))
            d.setdefault("duration_mode", "manual")
        # v7：旧 fx 字段 → effects 列表；补槽位新字段；旧秒数保留为「手动覆盖」，默认改自动
        if d.get("format_version") in (2, 3, 4, 5, 6):
            from .effects import effects_from_legacy
            for item in d["layers"]:
                item.setdefault("effects", effects_from_legacy(item))
                item.setdefault("slot_name", "")
                item.setdefault("slot_type", "image")
                item.setdefault("slot_fit", "follow")
            # 旧模板的 seconds 是 5 这种「循环周期」，迁移后默认改自动（时长=最长 GIF）
            if "duration_mode" not in d:
                d["duration_mode"] = "auto"
            else:
                # 已经是 v6 的 auto/manual 语义：保留；manual 时 seconds 保留为手动值
                pass
        validate(d)
        if set(names) - refs(d) - {"template.json", "cover.png"}:
            raise ValueError("模板含不支持的文件")
        assets = {}
        pixels = 0
        for k in refs(d):
            counts = {len(l["gif"]) or 1 for l in d["layers"] if l["asset"] == k}
            if any(l["matte"] == k for l in d["layers"]):
                counts.add(1)
            if len(counts) != 1:
                raise ValueError("同一素材的帧数不一致")
            im = read_picture(io.BytesIO(z.read(k)), frames=counts.pop())
            pixels += im.width * im.height
            if pixels > MAX_PIXELS:
                raise ValueError("素材总像素过大")
            assets[k] = im
        # Early v1.5 stored an imported alpha mask as crop option 4.
        if d["format_version"] == 2:
            for item in d["layers"]:
                if item["mask"] == 4:
                    item["mask"] = 0
                else:
                    item["matte"] = ""
            assets = {key: assets[key] for key in refs(d)}
        d["format_version"] = 7
        return d, assets


# ---------------------------------------------------------------- 组合包 ----
SET_FORMAT = "neko-set"


def save_set(path, entries):
    """把多个展柜模板包打成一个可整套备份/分享的组合包。

    entries: list of dict，每项 {"file": 源 .neko 路径, "kind": 展柜类型, "name": 名称}；
    包内为 manifest.json + items/<序号>.neko（原样拷贝，不二次解包）。
    返回写入路径；空列表或源文件缺失直接报错。
    """
    if not entries:
        raise ValueError("组合包至少需要一个模板")
    manifest_items = []
    for i, e in enumerate(entries):
        src = e.get("file")
        if not src or not os.path.isfile(src):
            raise ValueError(f"模板不存在：{src}")
        manifest_items.append({
            "file": f"items/{i}.neko",
            "kind": str(e.get("kind", "")),
            "name": str(e.get("name", "")),
            "order": i,
        })
    manifest = {"format": SET_FORMAT, "count": len(manifest_items), "items": manifest_items}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
        for i, e in enumerate(manifest_items):
            z.write(entries[i]["file"], e["file"])
    return path


def read_set(path):
    """读取组合包并解包到临时目录，返回 (manifest, 目录路径)。

    解包目录下 items/<i>.neko 可直接交给 load_bundle；调用方用完自行删除临时目录。
    校验格式、大小与 manifest 合法性，损坏/非组合包直接报错。
    """
    if Path(path).stat().st_size > 150 * 1024**2:
        raise ValueError("组合包超过 150 MB")
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if "manifest.json" not in names:
            raise ValueError("不是有效的模板组合包")
        manifest = json.loads(z.read("manifest.json"))
        if manifest.get("format") != SET_FORMAT:
            raise ValueError("组合包格式不匹配")
        items = manifest.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError("组合包清单为空")
        tmp = tempfile.mkdtemp(prefix="neko-set-")
        z.extractall(tmp)
    return manifest, tmp
