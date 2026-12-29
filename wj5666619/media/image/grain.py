"""胶片颗粒噪点滤镜：在 RGB 通道叠加均匀噪声，保留 alpha，纯本地。

不碰 Qt、不调 ffmpeg；调用方：作图坊颗粒工具 widget。
"""
import numpy as np
from PIL import Image


def grain(im, amount=12, colored=False):
    """给图片叠加胶片颗粒噪点，返回新 RGBA Image。

    amount: 0-100，噪点强度（对应噪声标准差）；0 时返回原图拷贝。
    colored: False 为亮度颗粒（三通道同一份灰度噪声）；True 为彩色颗粒（各通道独立噪声）。
    alpha 通道不参与噪点叠加。
    """
    im = im.convert("RGBA")
    amt = max(0.0, min(100.0, float(amount)))
    if amt <= 0:
        return im.copy()

    arr = np.asarray(im).astype(np.float32)
    h, w = arr.shape[:2]
    if colored:
        noise = np.random.normal(0.0, amt, (h, w, 3))
    else:
        gray = np.random.normal(0.0, amt, (h, w))
        noise = np.stack([gray, gray, gray], axis=-1)

    arr[:, :, :3] = np.clip(arr[:, :, :3] + noise, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")
