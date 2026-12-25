"""Deterministic preview/export compositor. Time is normalized to one loop."""

from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont, ImageOps
from wj5666619.common.paths import resource_path
from wj5666619.media.geometry import calc_specs, is_repeating, source_size
from .guide import make_guide_disc
from .artwork import settings
from .border_motion import animate
from .template import ART, FEATURE, RIGHT
from .animation import clip_frame, effective_seconds
from .effects_render import apply as apply_effects, particle_layer, draw_particles


@lru_cache(32)
def font(size, face=0):
    try:
        return ImageFont.truetype(
            (
                "msyh.ttc",
                "simhei.ttf",
                "simsun.ttc",
                resource_path("data/resource/fonts/ShanHaiXiaRiYanHuoW-2.ttf"),
            )[face],
            size,
        )
    except OSError:
        return ImageFont.truetype(
            resource_path("data/resource/fonts/ShanHaiXiaRiYanHuoW-2.ttf"), size
        )


def bg_box(size):
    w, h = size
    _, _, x, y, _, height = calc_specs(w, h)[0]
    return x, y, min(height, source_size(w, h, is_repeating(w, h))[1] - y)


def background(im, size):
    x, y, _ = bg_box(im.size)
    w, h = size
    if is_repeating(*im.size):
        out = Image.new("RGBA", size)
        for a in range(-x % 512 - 512, w, 512):
            for b in range(-y % 512 - 512, h, 512):
                out.paste(im, (a, b))
        return out
    if x < 0 or y >= im.height or x + w > im.width:
        return ImageOps.fit(im.convert("RGBA"), size)
    return im.convert("RGBA").crop((x, y, x + w, y + h))


def slices(d):
    if d["kind"] == ART:
        return [("主图", 0, 506), ("侧图", RIGHT, RIGHT + 100)]
    return [("作品", 0, d["w"])]


def size_of(l):
    return tuple(max(1, round(l[k] * l["scale"] / 100)) for k in ("w", "h"))


def picture(l, source, assets, text, render_text=None):
    w, h = size = size_of(l)
    m = l["mask"]
    if source is not None and l["contain"]:
        source = ImageOps.pad(source, size, color=(0, 0, 0, 0))
    if text is not None:
        im = Image.new("RGBA", size)
        if text and render_text:
            im = render_text(size, text, l)
        elif text:
            draw = ImageDraw.Draw(im)
            f = font(max(1, round(l["font"] * l["scale"] / 100)))
            draw.text((w / 2, h / 2), text, font=f, anchor="mm", fill=l["color"])
    elif source is None:
        im = Image.new("RGBA", size, "#294b65" if m else "#345d7b")
        draw = ImageDraw.Draw(im)
        draw.text(
            (w / 2, h / 2),
            "+",
            font=font(min(80, max(8, w // 4))),
            fill="#9adaff",
            anchor="mm",
        )
    elif m in (1, 2) and w == h and w <= 640 and not l["stroke"]:
        im = make_guide_disc(
            source,
            w,
            False,
            l["ox"] / 100,
            l["oy"] / 100,
            l["zoom"] / 100,
            fill_bg=False,
            ss=4 if w <= 160 else 2,
        )
        if m == 2:
            ImageDraw.Draw(im).ellipse(
                (w * 0.445, h * 0.445, w * 0.555, h * 0.555), fill=(0, 0, 0, 0)
            )
        m = 0
    else:
        k = min(source.width / w, source.height / h) * 100 / l["zoom"]
        a, b = w * k, h * k
        x = (source.width - a) * (l["ox"] + 100) / 200
        y = (source.height - b) * (l["oy"] + 100) / 200
        im = source.resize(
            size,
            Image.Resampling.LANCZOS,
            (max(0, x), max(0, y), min(source.width, x + a), min(source.height, y + b)),
        )
    box = (0, 0, w - 1, h - 1)
    if l["stroke"]:
        ImageDraw.Draw(im).rounded_rectangle(
            box, l["radius"] if m == 3 else 0, outline=l["color"], width=l["stroke"]
        )
    if m:
        mask = Image.new("L", size)
        pen = ImageDraw.Draw(mask)
        if m in (1, 2):
            pen.ellipse(box, 255)
            if m == 2:
                pen.ellipse((w * 0.445, h * 0.445, w * 0.555, h * 0.555), 0)
        elif m == 3:
            pen.rounded_rectangle(box, l["radius"], 255)
        im.putalpha(ImageChops.multiply(im.getchannel("A"), mask))
    if l["matte"] and l["matte_enabled"]:
        stencil = assets[l["matte"]].getchannel("A")
        ratio = l["ms"] / l["scale"]
        if ratio == 1 and not l["mx"] and not l["my"]:
            alpha = stencil.resize(size, Image.Resampling.LANCZOS)
        else:
            sx, sy = stencil.width / (w * ratio), stencil.height / (h * ratio)
            alpha = stencil.transform(
                size,
                Image.Transform.AFFINE,
                (
                    sx,
                    0,
                    stencil.width / 2 - (w / 2 + l["mx"]) * sx,
                    0,
                    sy,
                    stencil.height / 2 - (h / 2 + l["my"]) * sy,
                ),
                Image.Resampling.BICUBIC,
                fillcolor=0,
            )
        im.putalpha(ImageChops.multiply(im.getchannel("A"), alpha))
    return im


class Scene:
    def __init__(self, d, assets, render_text=None, factor=1):
        self.render_text = render_text
        self.factor = factor
        self.d, self.assets = d, assets
        self.cache = {}
        self.cost = 0

    def enlarged(self, factor):
        doc = dict(self.d, w=self.d["w"] * factor, h=self.d["h"] * factor, layers=[])
        for item in self.d["layers"]:
            scaled = item.copy()
            for key in (
                "x",
                "y",
                "w",
                "h",
                "font",
                "radius",
                "glow",
                "stroke",
                "drift",
                "mx",
                "my",
                "outline",
            ):
                scaled[key] *= factor
            # Full-width artwork has an odd 615px canvas. Retain the exact left
            # edge when zooming instead of scaling a rounded center coordinate.
            for axis, extent in (("x","w"), ("y","h")):
                if item[extent] == self.d[extent] and item[axis] == item[extent] // 2:
                    scaled[axis] = scaled[extent] / 2
            doc["layers"].append(scaled)
        return Scene(doc, self.assets, self.render_text, factor)

    def source(self, l):
        key = l["asset"]
        if not key and l["link"]:
            key = next(
                (
                    i["asset"]
                    for i in reversed(self.d["layers"])
                    if not i["link"] and i["asset"]
                ),
                "",
            )
        return self.assets.get(key)

    def gif_source(self, l, source, t, total=None):
        delays = l.get("gif")
        if not delays or source is None:
            return source
        idx = clip_frame(delays,t,total if total is not None else effective_seconds(self.d))
        count = l.get("_source_count",len(delays))
        fw = source.width // count
        if fw <= 0:
            return source

        def tile(index):
            return source.crop((index*fw,0,(index+1)*fw,source.height))

        if idx < count:
            return tile(idx)
        if l.get("_return") == "reverse":
            return tile(2*count-2-idx)
        alpha = (idx-count+1)/(len(delays)-count+1)
        return Image.blend(tile(count-1).convert("RGBa"),tile(0).convert("RGBa"),alpha).convert("RGBA")

    def frame(self, t, bg=None):
        d = self.d
        total = effective_seconds(d)
        out = Image.new("RGBA", (d["w"], d["h"]), None if d["transparent"] else d["bg"])
        if bg is not None:
            out.alpha_composite(bg)
        for index, l in enumerate(d["layers"]):
            if not l["visible"]:
                continue
            particle = particle_layer(l)
            if particle and not (l["asset"] or l["text"] or l["link"]):
                self._overlay_particles(out, l, t, total)
                continue
            source = self.source(l)
            source = self.gif_source(l, source, t, total)
            text = l["text"] or None
            is_gif = bool(l.get("gif"))
            if index in self.cache and not is_gif:
                im = self.cache[index]
            else:
                im = picture(l, source, self.assets, text, self.render_text)
                if not is_gif and self.cost + im.width * im.height < 16000000:
                    self.cache[index] = im
                    self.cost += im.width * im.height
            if d["kind"] in (ART, FEATURE):
                frame_settings = settings(source)
                if frame_settings and frame_settings[6] != "无":
                    im = animate(im, frame_settings, d["kind"], t, self.factor)
            # 图层自身角度
            angle = l["angle"]
            if angle:
                im = im.rotate(-angle, Image.Resampling.BICUBIC, expand=True)
            # 特效列表（按顺序套用）
            res = apply_effects(im, l, t, self.factor, total)
            im = res.im
            x = l["x"] + res.dx
            y = l["y"] + res.dy
            opacity = l["opacity"] / 100 * res.opacity
            if opacity < 1:
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v: v * opacity))
            left, top = round(x - im.width / 2), round(y - im.height / 2)
            out.alpha_composite(im, (left, top))
            if particle:
                self._overlay_particles(out, l, t, total)
        return out

    def _overlay_particles(self, out, layer, t, total):
        sheet = Image.new("RGBA", out.size)
        draw_particles(sheet, layer, t, total)
        sheet.putalpha(sheet.getchannel("A").point(lambda x: x * layer["opacity"] / 100))
        out.alpha_composite(sheet)
