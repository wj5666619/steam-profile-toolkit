"""静态图调节：亮度 / 对比度 / 饱和度 / 色相 / 锐度 / 模糊，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊图像调节工具 widget。
"""
from PIL import Image, ImageEnhance, ImageFilter


def _hue_rotate(im, hue_deg):
    """把 RGB 色相环旋转 hue_deg（-180~180）度，保留 alpha。"""
    if not hue_deg:
        return im
    alpha = im.getchannel("A")
    hsv = im.convert("HSV")
    h, s, v = hsv.split()
    shift = int(round((hue_deg % 360) / 360.0 * 255))
    if shift:
        h = h.point(lambda p: (p + shift) % 256)
    rotated = Image.merge("HSV", (h, s, v)).convert("RGBA")
    rotated.putalpha(alpha)
    return rotated


def adjust(im, *, brightness=1.0, contrast=1.0, saturation=1.0,
           hue=0.0, sharpness=1.0, blur=0.0):
    """返回调节后的新 RGBA Image。

    数值约定：1.0 / 0 为不调节；brightness/contrast/saturation/sharpness 为倍率，
    hue 为角度（度），blur 为高斯模糊半径（px）。
    """
    out = im.convert("RGBA")
    if brightness != 1.0:
        out = ImageEnhance.Brightness(out).enhance(float(brightness))
    if contrast != 1.0:
        out = ImageEnhance.Contrast(out).enhance(float(contrast))
    if saturation != 1.0:
        out = ImageEnhance.Color(out).enhance(float(saturation))
    if sharpness != 1.0:
        out = ImageEnhance.Sharpness(out).enhance(float(sharpness))
    if hue:
        out = _hue_rotate(out, float(hue))
    if blur and blur > 0:
        out = out.filter(ImageFilter.GaussianBlur(radius=float(blur)))
    return out
