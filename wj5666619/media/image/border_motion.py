"""Playback of perimeter effects over an already rasterized transparent frame."""
from colorsys import hsv_to_rgb
from math import sin, pi
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageColor
from .template import RIGHT, ART
from .artwork import EDGE
from .animation import Track


def animate(image, values, kind, t, factor=1):
    _, color, weight, margin, _, split, motion, cycles, strength = values
    standalone = values[0] == EDGE
    phase = Track(1., cycles).at(t).phase
    power = strength / 100
    if motion == "无":
        return image
    if motion == "霓虹呼吸":
        amount = (1 - sin(2*pi*phase))*.5*power
        result = image.copy()
        result.putalpha(image.getchannel("A").point(lambda v: v*(1-.78*amount)))
        return result
    if motion == "幻彩":
        hue = tuple(round(v*255) for v in hsv_to_rgb(phase, .75, 1))
        result = Image.blend(image, Image.new("RGBA",image.size,hue),power)
        result.putalpha(image.getchannel("A"))
        return result
    if split and kind == ART and image.width == (RIGHT+100)*factor:
        result = Image.new("RGBA", image.size)
        for start,end in ((0,506),(RIGHT,RIGHT+100)):
            tile = image.crop((start*factor,0,end*factor,image.height))
            result.paste(animate(tile,values,None,t,factor),(start*factor,0))
        return result
    w,h = image.size
    inset = min((margin+weight/2)*factor, min(w,h)*.22)
    a,b = w-2*inset,h-2*inset
    if min(a,b) < 1:
        return image
    length = 2*(a+b)

    def point(d, offset=0):
        d %= length
        if d < a:
            return inset+d, inset+offset
        if d < a+b:
            return w-inset-offset, inset+d-a
        if d < 2*a+b:
            return w-inset-(d-a-b), h-inset-offset
        return inset+offset, h-inset-(d-2*a-b)

    head = phase*length
    light = Image.new("L",image.size)
    pen = ImageDraw.Draw(light)
    if motion == "流光":
        # A tapered highlight travels across the original ornament alpha.
        for i in range(100):
            d = head-(99-i)*length*.003
            pen.line([point(d),point(d+length*.003)],fill=round(255*(i/99)**2),
                     width=120*factor)
        light = light.filter(ImageFilter.GaussianBlur(5*factor))
        light = ImageChops.multiply(light,image.getchannel("A"))
        result = Image.new("RGBA", image.size) if standalone else image.copy()
        if not standalone:
            result.putalpha(image.getchannel("A").point(lambda v: v*(1-.5*power)))
    else:
        # A periodic, multi-frequency displacement keeps arcs stable between frames.
        for branch in range(2):
            last = None
            for i in range(81):
                d = head + branch*length*.5 + (i-80)*length*.0024
                q = 2*pi*d/length
                offset = (7+5*sin(31*q)+3*sin(83*q+phase*2*pi)+2*sin(191*q))*factor
                pos = point(d,offset)
                if last:
                    pen.line([last,pos],round(255*(i/80)**.55),max(1,round(weight*.65*factor)) if standalone else 2*factor)
                if i in (41,57,73):
                    pen.line([pos,point(d+6*factor,offset+10*factor),
                              point(d+3*factor,offset+14*factor),
                              point(d+14*factor,offset+25*factor)],155,factor)
                last = pos
        result = Image.new("RGBA", image.size) if standalone else image.copy()
    halo = light.filter(ImageFilter.GaussianBlur(4*factor))
    tint = ImageColor.getrgb(color)
    core = tuple(round(165+.35*c) for c in tint) if standalone else (255,255,255)
    for mask, rgb, gain in [(halo,tint,3.6),(light,core,1.6)]:
        overlay = Image.new("RGBA",image.size,rgb)
        overlay.putalpha(mask.point(lambda v: min(255, v*power*gain)))
        result.alpha_composite(overlay)
    return result
