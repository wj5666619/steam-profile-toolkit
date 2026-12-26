"""Image-only encoders for the compression queue."""
import shutil
from PIL import Image, ImageOps
from .template_gif import GifWriter, fit_files
from .smart_gif import optimize_gif


def compress_picture(source, dest, limit, cancelled):
    with Image.open(source) as original:
        if getattr(original,"is_animated",False):
            return False
        im = ImageOps.exif_transpose(original)
        png = original.format == "PNG"
        best = source
        trial = dest.with_name("try"+dest.suffix)
        for quality in ((0,256,128,64,32,16) if png else (94,86,76,64,48,32,20)):
            if cancelled():
                raise ValueError("已取消")
            if png:
                frame = im.convert("RGBA").quantize(quality) if quality else im
                frame.save(trial,optimize=True)
            else:
                frame = im.convert("RGB") if original.format=="JPEG" else im
                frame.save(trial,quality=quality,optimize=True)
            if trial.stat().st_size < best.stat().st_size:
                trial.replace(dest)
                best = dest
            if best == dest and (not limit or dest.stat().st_size < limit):
                break
        if best == source:
            shutil.copyfile(source,dest)
    return True


def optimize_animation(source,dest,limit,cancelled,notify):
    # Some Steam exports use 0x21 as the trailer. Normalize a private copy only.
    if source.suffix.lower()==".gif":
        copy = dest.with_name("input.gif")
        shutil.copyfile(source,copy)
        with copy.open("r+b") as stream:
            stream.seek(-1,2)
            if stream.read(1)==b"!":
                stream.seek(-1,2)
                stream.write(b";")
        source = copy
    delays = []
    with Image.open(source) as im, dest.open("wb") as file:
        writer = GifWriter(file,256)
        for index in range(10000):
            if cancelled():
                raise ValueError("已取消")
            try:
                im.seek(index)
            except EOFError:
                break
            rgba = im.convert("RGBA")
            delay = max(10,im.info.get("duration",100))
            writer.add(rgba,delay)
            delays.append(delay)
        else:
            raise ValueError("动画帧数过多，请先裁短")
        writer.finish()
    if limit and dest.stat().st_size >= limit:
        fit_files([dest],delays,256,cancelled,notify,limit)
    if source.suffix.lower()==".gif" and dest.stat().st_size > source.stat().st_size:
        shutil.copyfile(source,dest)
    # gifsicle 无损二次优化（-O3 --careful，不加 lossy）：产出更小才替换；
    # 不可用 / 失败 / 超时 / 更大都保留当前产物，不破坏已编码结果。
    trial = dest.with_name("gifsicle_opt.gif")
    if optimize_gif(dest, trial, cancel=cancelled) and trial.is_file():
        if trial.stat().st_size < dest.stat().st_size:
            shutil.move(trial, dest)
        else:
            trial.unlink(missing_ok=True)
