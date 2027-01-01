"""特效渲染：把图层的 effects 列表按顺序套到当前帧图像上，并处理粒子层。

只依赖 PIL；被 scene.Scene 的 frame() 调用。
"""

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps
from math import sin, cos, tau
from types import MappingProxyType
from .animation import effect_track, is_particle


class Result:
    """特效对当前图层的一次作用结果。"""
    __slots__ = ("im", "dx", "dy", "opacity")

    def __init__(self, im, dx=0.0, dy=0.0, opacity=1.0):
        self.im = im
        self.dx = dx
        self.dy = dy
        self.opacity = opacity


def _rot(im, angle, pivot_x=50.0, pivot_y=50.0):
    if not angle:
        return im
    dx = im.width * (pivot_x - 50.0) / 100.0
    dy = im.height * (pivot_y - 50.0) / 100.0
    rad = angle * 3.141592653589793 / 180.0
    import math
    cdx = dx * (1 - math.cos(rad)) + dy * math.sin(rad)
    cdy = dy * (1 - math.cos(rad)) - dx * math.sin(rad)
    return im.rotate(-angle, Image.Resampling.BICUBIC, expand=True, translate=(cdx, cdy))


def apply(im, layer, t, factor=1.0, total=2.0, *, preview_limits=False):
    """Render effects in stack order. Untrusted web previews use tighter limits."""
    result = Result(im)
    for effect in layer.get("effects") or ():
        if preview_limits and (max(result.im.size)>3200 or result.im.width*result.im.height>3000000):
            raise ValueError("preview layer too large")
        key = effect["type"]
        if is_particle(key):
            continue
        sample = effect_track(effect,total).at(t)
        RENDERERS[key](result,effect.get("params") or {},sample,factor)
    return result


def rotate(out, p, frame, factor):
    out.im = _rot(out.im,frame.phase * (-360 if p.get("direction") else 360))


def sway(out, p, frame, factor):
    out.im = _rot(out.im,float(p.get("amplitude",10.))*frame.oscillation)


def float_y(out, p, frame, factor):
    out.dy += float(p.get("amplitude",6.))*factor*frame.oscillation


def breathe(out, p, frame, factor):
    k = 1 + .01*float(p.get("amplitude",4.))*frame.oscillation
    if abs(k-1) > 1e-4:
        size = tuple(max(1,round(side*k)) for side in out.im.size)
        out.im = out.im.resize(size,Image.Resampling.BICUBIC)


def flip(out, p, frame, factor):
    # 半周镜像交替，模拟绕竖直轴翻面到背面；真透视不在 Pillow 能力内。
    if frame.oscillation < 0:
        out.im = out.im.transpose(Image.FLIP_LEFT_RIGHT)


def move(out, p, frame, factor):
    delta = float(p.get("amplitude",20.))*factor*frame.oscillation
    if p.get("direction"):
        out.dy += delta
    else:
        out.dx += delta


def shake(out, p, frame, factor):
    strength = float(p.get("strength",4.))*factor
    out.dx += strength*sin(frame.angle*3+.4)
    out.dy += strength*cos(frame.angle*5+1.1)


def flicker(out, p, frame, factor):
    if frame.phase >= .5:
        out.opacity *= max(0.,min(100.,float(p.get("min",30.))))/100


def fade_in(out, p, frame, factor):
    out.opacity *= frame.envelope


def image_filter(fn):
    def render(out,p,frame,factor):
        out.im = fn(out.im,p,factor)
    return render


def _glow(im, p, factor):
    strength = float(p.get("strength", 40.0))
    s = max(0.0, min(1.0, strength / 100.0))
    if s <= 0:
        return im
    radius = max(1.0, float(p.get("radius", 10.0)) * factor)
    pad = int(round(radius * 2))
    color = p.get("color", "#8fd0ff")
    halo = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), color)
    alpha = Image.new("L", halo.size)
    alpha.paste(im.getchannel("A"), (pad, pad))
    blur = alpha.filter(ImageFilter.GaussianBlur(radius))
    blur = blur.point(lambda v: min(255, int(v * (0.6 + 1.4 * s))))
    halo.putalpha(blur)
    halo.alpha_composite(im, (pad, pad))
    return halo


def _outline(im, p, factor=1):
    width = max(1, int(round(float(p.get("width", 2.0)))))
    color = p.get("color", "#ffffff")
    a = im.getchannel("A")
    grown = a.filter(ImageFilter.MaxFilter(width * 2 + 1))
    ring = Image.new("RGBA", im.size, color)
    ring.putalpha(grown)
    ring.alpha_composite(im)
    return ring


def _shadow(im, p, factor):
    dx = int(round(float(p.get("dx", 4.0)) * factor))
    dy = int(round(float(p.get("dy", 6.0)) * factor))
    blur = max(0.0, float(p.get("blur", 8.0)) * factor)
    color = p.get("color", "#000000")
    pad = int(round(abs(blur) * 2 + max(abs(dx), abs(dy))))
    out = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    alpha = Image.new("L", out.size, 0)
    alpha.paste(im.getchannel("A"), (pad + dx, pad + dy))
    if blur > 0:
        alpha = alpha.filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new("RGBA", out.size, color)
    sh.putalpha(alpha)
    out.alpha_composite(sh)
    out.alpha_composite(im, (pad, pad))
    return out


def glitch(result, p, frame, factor):
    rand = frame.random_step(seed=17, steps=16, quiet=.06)
    if rand is None:
        return
    strength = max(1,int(round(float(p.get("strength",8.)))))
    im = result.im
    out = im.copy()
    bands = 6
    bh = max(1, im.height // bands)
    for i in range(bands):
        if i*bh >= im.height or rand.random() > 0.45:
            continue
        y0 = i * bh
        y1 = min(im.height, y0 + bh)
        band = im.crop((0, y0, im.width, y1))
        shift = rand.randint(-strength, strength)
        out.paste(band, (shift, y0))
    result.im = out


def wave(result, p, frame, factor):
    im = result.im
    strength = float(p.get("strength",6.))*factor
    ph = frame.angle
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for y in range(im.height):
        off = int(round(strength * sin(ph + y / max(1.0, im.height) * tau * 2)))
        row = im.crop((0, y, im.width, y + 1))
        out.paste(row, (off, y) if off else (0, y))
    result.im = out


def _blur(im, p, factor):
    radius = float(p.get("radius", 4.0)) * factor
    if radius <= 0:
        return im
    return im.filter(ImageFilter.GaussianBlur(radius))


def _brightness(im, p, factor):
    v = float(p.get("level", 100.0)) / 100.0
    if abs(v - 1.0) <= 1e-4:
        return im
    return ImageEnhance.Brightness(im).enhance(v)


def _contrast(im, p, factor):
    v = float(p.get("level", 100.0)) / 100.0
    if abs(v - 1.0) <= 1e-4:
        return im
    return ImageEnhance.Contrast(im).enhance(v)


def _saturation(im, p, factor):
    v = float(p.get("level", 100.0)) / 100.0
    if abs(v - 1.0) <= 1e-4:
        return im
    return ImageEnhance.Color(im).enhance(v)


def _sharpness(im, p, factor):
    v = float(p.get("level", 100.0)) / 100.0
    if abs(v - 1.0) <= 1e-4:
        return im
    return ImageEnhance.Sharpness(im).enhance(v)


def _vibrance(im, p, factor):
    # 自然饱和：低饱和像素增益更多，高饱和少动，避免肤色/亮色过爆。
    v = float(p.get("level", 100.0)) / 100.0
    if abs(v - 1.0) <= 1e-4:
        return im
    k = v - 1.0
    hsv = im.convert("HSV")
    h, s, ch = hsv.split()

    def op(x):
        return int(max(0, min(255, round(x + k * (255 - x)))))

    s2 = s.point(op)
    out = Image.merge("HSV", (h, s2, ch)).convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out


def _temperature(im, p, factor):
    # 正=暖（提红压蓝），负=冷（提蓝压红）。
    t = float(p.get("level", 0.0)) / 100.0 * 40.0
    if abs(t) <= 1e-4:
        return im
    r, g, b, a = im.split()
    if t >= 0:
        r2 = r.point(lambda x: min(255, int(round(x + t))))
        b2 = b.point(lambda x: max(0, int(round(x - t))))
    else:
        d = -t
        r2 = r.point(lambda x: max(0, int(round(x - d))))
        b2 = b.point(lambda x: min(255, int(round(x + d))))
    return Image.merge("RGBA", (r2, g, b2, a))


def _tint(im, p, factor):
    s = max(0.0, min(1.0, float(p.get("strength", 40.0)) / 100.0))
    if s <= 0:
        return im
    layer = Image.new("RGBA", im.size, p.get("color", "#67d5ff"))
    layer.putalpha(layer.getchannel("A").point(lambda v: int(v * s)))
    out = im.copy()
    out.alpha_composite(layer)
    return out


def _grayscale(im, p, factor):
    v = min(1.0, float(p.get("level", 100.0)) / 100.0)
    if v <= 1e-4:
        return im
    rgb = im.convert("RGB")
    gray = rgb.convert("L")
    gray_rgb = Image.merge("RGB", (gray, gray, gray))
    out = Image.blend(rgb, gray_rgb, v)
    out.putalpha(im.getchannel("A"))
    return out


def _invert(im, p, factor):
    s = min(1.0, float(p.get("strength", 0.0)) / 100.0)
    if s <= 1e-4:
        return im
    rgb = im.convert("RGB")
    inv = ImageOps.invert(rgb)
    out = Image.blend(rgb, inv, s)
    out.putalpha(im.getchannel("A"))
    return out


def _vignette(im, p, factor):
    s = min(1.0, float(p.get("strength", 40.0)) / 100.0)
    if s <= 1e-4:
        return im
    w, h = im.size
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    mx = max(1, int(w * 0.12))
    my = max(1, int(h * 0.12))
    d.ellipse((mx, my, w - mx, h - my), fill=255)
    blur = max(8.0, (w + h) * 0.09)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    alpha = mask.point(lambda v: int((255 - v) / 255 * 255 * s))
    shade = Image.new("RGBA", im.size, (0, 0, 0, 255))
    shade.putalpha(alpha)
    out = im.copy()
    out.alpha_composite(shade)
    return out


def _pixelate(im, p, factor):
    size = max(2, int(round(float(p.get("size", 8.0)))))
    if size <= 1:
        return im
    w, h = im.size
    low = im.resize((max(1, w // size), max(1, h // size)), Image.Resampling.BOX)
    return low.resize(im.size, Image.Resampling.NEAREST)


def _sepia(im, p, factor):
    v = min(1.0, float(p.get("level", 100.0)) / 100.0)
    if v <= 1e-4:
        return im
    rgb = im.convert("RGB")
    gray = rgb.convert("L")
    sep = ImageOps.colorize(gray, black=(59, 47, 28), white=(242, 224, 182))
    out = Image.blend(rgb, sep.convert("RGB"), v)
    out.putalpha(im.getchannel("A"))
    return out


def _fade(im, p, factor):
    v = min(1.0, float(p.get("level", 40.0)) / 100.0)
    if v <= 1e-4:
        return im
    rgb = im.convert("RGB")
    low = ImageEnhance.Contrast(rgb).enhance(1 - 0.45 * v)
    gray = low.convert("L")
    gray_rgb = Image.merge("RGB", (gray, gray, gray))
    out = Image.blend(low, gray_rgb, 0.45 * v)
    out.putalpha(im.getchannel("A"))
    return out


RENDERERS = MappingProxyType({
    "rotate": rotate, "sway": sway, "float": float_y, "breath": breathe,
    "flip": flip, "move": move, "shake": shake, "flicker": flicker, "fadein": fade_in,
    "glitch": glitch, "wave": wave, "glow": image_filter(_glow),
    "outline": image_filter(_outline), "shadow": image_filter(_shadow),
    "blur": image_filter(_blur),
    "brightness": image_filter(_brightness), "contrast": image_filter(_contrast),
    "saturation": image_filter(_saturation),
    "sharpness": image_filter(_sharpness), "vibrance": image_filter(_vibrance),
    "temperature": image_filter(_temperature),
    "tint": image_filter(_tint),
    "grayscale": image_filter(_grayscale), "invert": image_filter(_invert),
    "vignette": image_filter(_vignette), "pixelate": image_filter(_pixelate),
    "sepia": image_filter(_sepia), "fade": image_filter(_fade),
})


def particle_layer(layer):
    return next((e for e in layer.get("effects") or () if is_particle(e["type"])),None)


def falling(draw, layer, p, frame, aspect):
    count = int(round(float(p.get("count",42.))))
    size = float(p.get("size",12.))
    drift = float(p.get("drift",30.))
    color = p.get("color","#ffffff")
    w,h = max(1,layer["w"]),max(1,layer["h"])
    left,top = layer["x"]-w/2,layer["y"]-h/2
    for radius,life,origin in frame.particles(count):
        r = radius*size/12.
        x = int(left+(origin*w+drift*life+10*sin(tau*life))%w)
        y = int(top+life*(h+2*r)-r)
        draw.ellipse((x-r,y-r*aspect,x+r,y+r*aspect), fill=color)


def rising(draw, layer, p, frame, aspect):
    # 气泡自下往上升起，空心细环，随 life 上移。
    count = int(round(float(p.get("count",36.))))
    size = float(p.get("size",10.))
    drift = float(p.get("drift",20.))
    color = p.get("color","#bfe9ff")
    w,h = max(1,layer["w"]),max(1,layer["h"])
    left,top = layer["x"]-w/2,layer["y"]-h/2
    for radius,life,origin in frame.particles(count):
        r = radius*size/12.
        x = int(left+(origin*w+drift*life+10*sin(tau*life))%w)
        y = int(top+h-(life*(h+2*r)-r))
        draw.ellipse((x-r,y-r*aspect,x+r,y+r*aspect), outline=color, width=max(1,int(round(r/3))))


PARTICLES = MappingProxyType({
    "snow": lambda draw,l,p,f: falling(draw,l,p,f,1.),
    "petal": lambda draw,l,p,f: falling(draw,l,p,f,.45),
    "bubble": lambda draw,l,p,f: rising(draw,l,p,f,1.),
})


def draw_particles(canvas, layer, t, total=2.0):
    draw = ImageDraw.Draw(canvas)
    rendered = False
    for effect in layer.get("effects") or ():
        key = effect["type"]
        if is_particle(key):
            sample = effect_track(effect,total).at(t)
            PARTICLES[key](draw,layer,effect.get("params") or {},sample)
            rendered = True
    return rendered
