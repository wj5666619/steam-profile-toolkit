# 一次性/可复跑：压缩 website/assets 静态图，降低首屏下载体积。
# 原图先备份到系统 TEMP，不进仓库；二维码保留足够分辨率以可扫码。
import os
import shutil
from PIL import Image

BASE = r"D:\myq\EN相目\steam美化工具\website\assets"
BACKUP = os.path.join(os.environ["TEMP"], "sc-assets-backup")
os.makedirs(BACKUP, exist_ok=True)


def backup(name):
    src = os.path.join(BASE, name)
    dst = os.path.join(BACKUP, name)
    if not os.path.exists(dst):
        shutil.copy2(src, dst)


def kb(p):
    return round(os.path.getsize(p) / 1024, 1)


def optimize_png(name, max_w):
    backup(name)
    p = os.path.join(BASE, name)
    before = kb(p)
    im = Image.open(p)
    if im.width > max_w:
        h = round(im.height * max_w / im.width)
        im = im.resize((max_w, h), Image.LANCZOS)
    im.save(p, "PNG", optimize=True)
    print(f"{name}: {before}KB -> {kb(p)}KB  {Image.open(p).size}")


def optimize_jpg(name, quality=82):
    backup(name)
    p = os.path.join(BASE, name)
    before = kb(p)
    im = Image.open(p).convert("RGB")
    im.save(p, "JPEG", optimize=True, quality=quality)
    print(f"{name}: {before}KB -> {kb(p)}KB  {im.size}")


if __name__ == "__main__":
    optimize_png("telegram-group.png", 320)  # 1560 宽缩略卡片，压到 320
    optimize_png("qq-group.png", 200)
    optimize_png("logo.png", 128)
    optimize_jpg("hero.jpg", 82)
