"""图片等比放大：2×/3×/4×，可选轻量锐化（纯 Pillow，不碰 Qt / ffmpeg）。

不负责：不做 AI 超分（Real-ESRGAN 等大模型按需另接）；本模块只提供
确定性的插值放大，保证预览与输出一致。调用方：作图坊放大工具 widget。
"""
from PIL import Image, ImageFilter

_METHODS = {
    "lanczos": Image.LANCZOS,
    "bicubic": Image.BICUBIC,
    "bilinear": Image.BILINEAR,
    "nearest": Image.NEAREST,
}

FACTORS = (2, 3, 4)


def _clamp_factor(factor):
    try:
        f = int(round(float(factor)))
    except (TypeError, ValueError):
        f = 2
    return max(FACTORS[0], min(FACTORS[-1], f))


def upscale_image(src, factor=2, method="lanczos", sharpen=0.0):
    """返回放大后的新 RGBA Image。

    factor : 2 / 3 / 4（越界收敛到 2–4）
    method : lanczos / bicubic / bilinear / nearest
    sharpen: 0–1，>0 时叠一层 UnsharpMask 抵消插值带来的轻微发糊
    """
    im = src.convert("RGBA")
    factor = _clamp_factor(factor)
    w, h = im.size
    resample = _METHODS.get(method, Image.LANCZOS)
    out = im.resize((w * factor, h * factor), resample)
    amount = float(max(0.0, sharpen))
    if amount > 0:
        out = out.filter(ImageFilter.UnsharpMask(
            radius=1.2, percent=int(amount * 100), threshold=2))
    return out
