"""图标多尺寸打包：一张图导出多尺寸 PNG 并打成 ZIP，纯 Pillow + zipfile。

不碰 Qt、不调 ffmpeg；调用方：作图坊图标打包工具 widget。
"""
import io
import zipfile

from PIL import Image, ImageOps

ICON_SIZES = (16, 32, 64, 128, 184, 256)
# Steam 个人主页头像常用展示规格：64 列表 / 184 详情 / 512 高清原图。
AVATAR_SIZES = (64, 184, 512)


def render_icon(im, size):
    """把图 cover 居中缩放到 size×size，返回新 RGBA Image。"""
    im = im.convert("RGBA")
    return ImageOps.fit(im, (int(size), int(size)), Image.Resampling.LANCZOS)


def pack_icons(im, zip_path, sizes=ICON_SIZES, prefix="icon"):
    """把各尺寸 PNG 写入 ZIP，文件名 <prefix>_<size>.png。返回 ZIP 路径。"""
    sizes = [int(s) for s in sizes if int(s) > 0]
    if not sizes:
        raise ValueError("至少需要一个有效尺寸")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for size in sizes:
            buf = io.BytesIO()
            render_icon(im, size).save(buf, "PNG")
            z.writestr(f"{prefix}_{size}.png", buf.getvalue())
    return zip_path


def pack_panels(images, zip_path, prefix="panel"):
    """把一组面板 PNG 写入 ZIP，文件名 <prefix>_01.png 起编号。返回 ZIP 路径。"""
    images = [im for im in images if im is not None]
    if not images:
        raise ValueError("至少需要一个面板")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for i, im in enumerate(images, 1):
            buf = io.BytesIO()
            im.convert("RGBA").save(buf, "PNG")
            z.writestr(f"{prefix}_{i:02d}.png", buf.getvalue())
    return zip_path
