"""五等分的 Pillow 路径：贴舞台与静态切段。

不负责：不生成 ffmpeg 滤镜。
调用方：jobs.quint_job"""

import math
import os
import zipfile

from PIL import Image

from wj5666619.media.geometry import QUINT_DEFAULT_VIEW
from wj5666619.media.geometry import QUINT_H
from wj5666619.media.geometry import QUINT_W
from wj5666619.media.geometry import quint_normalize_view
from wj5666619.media.geometry import quint_segments



def quint_stage_image(src_img, view=None, size=None):
    """把任意源图按取景参数贴到舞台（默认 770×449），返回 RGB。
    预览与静态输出共用这一份逻辑，保证所见即所得。
    Pillow 的 paste 接受负坐标并自动裁掉越界部分，正好实现任意平移 + 黑边。"""
    W, H = size or (QUINT_W, QUINT_H)
    dx, dy, zoom, angle = quint_normalize_view(view or QUINT_DEFAULT_VIEW)
    src = src_img.convert("RGBA")
    sw0, sh0 = src.size
    ratio = max(W / max(1, sw0), H / max(1, sh0)) * zoom
    nw, nh = max(1, math.ceil(sw0 * ratio)), max(1, math.ceil(sh0 * ratio))
    src = src.resize((nw, nh), Image.LANCZOS)
    stage = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    # 用 -(多出像素//2) 而不是 (W-nw)//2：奇偶不一致时与旧版 crop 严格逐像素相同
    stage.paste(src, (int(round(-((nw - W) // 2) + dx)),
                      int(round(-((nh - H) // 2) + dy))))
    if angle:
        # Pillow 正角是逆时针；统一约定顺时针为正，所以取负
        stage = stage.rotate(-angle, resample=Image.BICUBIC, expand=False,
                             fillcolor=(0, 0, 0, 255))
    return stage.convert("RGB")




def quint_static_split(src_path, outdir, prefix, view=None):
    """静态图片/GIF 首帧：按 view 贴到 770×449 舞台，切 5 段。"""
    with Image.open(src_path) as src:
        frame = quint_stage_image(src, view)

    paths = []
    for i, (x, y, w, h) in enumerate(quint_segments()):
        out = os.path.join(outdir, f"{prefix}_part{i + 1}.gif")
        frame.crop((x, y, x + w, y + h)).convert("P", palette=Image.ADAPTIVE,
                                                 colors=256).save(out, save_all=True,
                                                                  duration=100, loop=0)
        paths.append(out)
    return paths


def quint_package_zip(paths, zip_path):
    """把五段 GIF 打成一个便于直接上传的 ZIP，part 顺序保持不变。

    返回生成的 ZIP 路径；paths 必须是已存在的切片文件。"""
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            z.write(p, os.path.basename(p))
    return zip_path
