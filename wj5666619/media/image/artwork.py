"""Artwork crops and original parametric border artwork."""
import json
import re
from PIL import Image
from wj5666619.media.geometry import calc_specs
from .crop import crop_one
from .template import ART, FEATURE, RIGHT, WIDTHS

MOTIONS = ("无", "流光", "闪电", "霓虹呼吸", "幻彩")
TAG = "wj5666619Border"


def artwork_base(kind, image, side=None):
    """Accept a Steam background, a finished strip or the two existing crops."""
    width = WIDTHS[1 if kind == ART else 2]
    if kind == ART and image.width == 506:
        if not side or side.size != (100, image.height):
            raise ValueError("请选择等高的 100px 侧图")
        result = Image.new("RGBA", (width, image.height))
        result.paste(image, (0, 0))
        result.paste(side, (RIGHT, 0))
    elif image.width in (width, 630):
        result = image.crop((0, 0, width, image.height))
    else:
        specs = calc_specs(*image.size)
        if kind == FEATURE:
            result = crop_one(image, *specs[2][2:])
        else:
            main, right = [crop_one(image, *spec[2:]) for spec in specs[:2]]
            if main.width != 506 or right.width != 100 or main.height != right.height:
                raise ValueError("背景宽度不足，无法切出完整主图和侧图")
            return artwork_base(kind, main, right)
    if result.width != width or not 64 <= result.height <= 2000:
        raise ValueError("请使用完整背景或高度为 64–2000px 的展柜切图")
    return result.convert("RGBA")


def settings(image):
    """Read baked frame metadata, including the original static six-field format."""
    try:
        values = json.loads(image.info[TAG])
        if not isinstance(values, list):
            return
        if len(values) == 6:
            values.extend(["无", 1, 80])
        s, color, weight, margin, glow, split, motion, cycles, strength = values
        if (isinstance(s, str) and 0 < len(s) <= 24
                and re.fullmatch("#[0-9a-fA-F]{6}", color)
                and type(weight) is int and 1 <= weight <= 8
                and type(margin) is int and 0 <= margin <= 32
                and type(glow) is bool and type(split) is bool
                and motion in MOTIONS and type(cycles) is int and 1 <= cycles <= 8
                and type(strength) is int and 1 <= strength <= 100):
            return tuple(values)
    except (AttributeError, KeyError, ValueError, TypeError, RecursionError):
        pass


EDGE = "贴边特效"


def edge_asset(size, kind, params):
    """Standalone perimeter mask. Its playback does not depend on a frame pattern."""
    from PIL import ImageDraw
    _, color, weight, margin, glow, split, effect, cycles, strength = params
    w, h = size
    out = Image.new("RGBA", size)
    draw = ImageDraw.Draw(out)
    panels = [(0, 506), (RIGHT, w)] if split and kind == ART else [(0,w)]
    for start, end in panels:
        pad = min(margin, (end-start-1)//2, (h-1)//2)
        draw.rectangle((start+pad,pad,end-pad-1,h-pad-1),outline=color,width=weight)
    out.info[TAG] = json.dumps([EDGE,color,weight,margin,glow,split,effect,cycles,strength])
    return out


def split_legacy_frames(doc, assets):
    """Migrate simple full-canvas animated frames in memory. Keep custom transforms intact."""
    from .template import layer
    from uuid import uuid4
    if doc["kind"] not in (ART, FEATURE):
        return
    w,h = doc["w"],doc["h"]
    pixels = sum(im.width*im.height for im in assets.values())
    for item in list(doc["layers"]):
        image = assets.get(item["asset"])
        cfg = settings(image)
        if not cfg or cfg[0] == EDGE or cfg[6] == "无":
            continue
        if (len(doc["layers"]) >= 32 or pixels+w*h > 32000000
                or item["effects"] or item["matte"] or item["gif"] or item["angle"]
                or item["slot"] or item["scale"] != 100 or item["mask"]
                or (item["w"],item["h"],item["x"],item["y"]) != (w,h,w//2,h//2)):
            continue
        index = next(i for i,l in enumerate(doc["layers"]) if l is item)
        if sum(l["asset"] == item["asset"] or l["matte"] == item["asset"] for l in doc["layers"]) != 1:
            continue
        still = image.copy()
        still.info[TAG] = json.dumps([*cfg[:6],"无",1,80])
        assets[item["asset"]] = still
        key = "assets/"+uuid4().hex+".png"
        assets[key] = edge_asset((w,h),doc["kind"],cfg)
        doc["layers"].insert(index+1,layer("贴边 · "+cfg[6],w,h,w//2,h//2,
            locked=True, asset=key, visible=item["visible"],opacity=item["opacity"]))
        pixels += w*h
