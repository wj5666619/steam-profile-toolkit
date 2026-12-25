"""Streaming GIF output with exact indexed-frame differences and synchronized retries."""
from PIL import Image, ImageChops, GifImagePlugin

from wj5666619.media.geometry import QUINT_MAX_BYTES

LIMIT = QUINT_MAX_BYTES


class GifWriter:
    def __init__(self, file, colors):
        self.file = file
        self.colors = min(colors, 255)
        self.pending = self.previous = None
        self.first = True

    def add(self, image, delay):
        opaque = image.getchannel("A").getextrema()[0] >= 128
        if self.pending:
            self.flush(opaque)
        else:
            self.first_opaque = opaque
        self.pending = image, delay, opaque

    def finish(self):
        self.flush(self.first_opaque)
        self.file.write(b";")
        self.pending = self.previous = None

    def flush(self, next_opaque):
        # Clear the entire frame before transparency appears, including at loop wrap.
        image, delay, opaque = self.pending
        retain = opaque and next_opaque
        rgb = image.convert("RGB")
        method = (Image.Quantize.MEDIANCUT if rgb.getcolors(self.colors)
                  else Image.Quantize.FASTOCTREE)
        q = rgb.quantize(colors=self.colors, method=method)
        q.putpalette(bytes(q.getpalette()).ljust(768, b"\0"))
        offset = (0, 0)
        if not opaque:
            q.paste(255, mask=image.getchannel("A").point(lambda v: 255 if v < 128 else 0))
        current = q.convert("RGB") if retain else None
        if retain and self.previous is not None:
            diff = ImageChops.difference(current, self.previous)
            box = diff.getbbox() or (0, 0, 1, 1)
            offset = box[:2]
            q = q.crop(box)
            r,g,b = diff.crop(box).split()
            same = ImageChops.lighter(r, ImageChops.lighter(g,b)).point(lambda v: 0 if v else 255)
            q.paste(255, mask=same)
        self.previous = current
        if self.first:
            header, _ = GifImagePlugin.getheader(q, info={"loop":0,"background":255,"optimize":False})
            self.file.writelines(header)
        self.file.writelines(GifImagePlugin.getdata(
            q, offset=offset, duration=delay, disposal=1 if retain else 2,
            transparency=255, include_color_table=not self.first))
        self.first = False


def grouped_delays(delays, count):
    """Group adjacent frames without changing the original time base."""
    edges = [round(i*len(delays)/count) for i in range(count+1)]
    return {a:sum(delays[a:b]) for a,b in zip(edges,edges[1:])}


def fit_files(paths, delays, colors, cancelled, notify, limit=None):
    limit = limit or LIMIT
    # Each trial starts from the original export, never a previous reduced palette.
    sizes = [p.stat().st_size for p in paths]
    if max(sizes) < limit:
        return ""
    n = len(delays)
    count = n
    for palette, ratio in ((192,1), (128,1), (128,.8), (96,.6), (64,.4), (48,.25), (32,.12)):
        if ratio == 1 and palette >= colors:
            continue
        if ratio < 1:
            floor = min(n, max(2, round(sum(delays)*6/1000)))
            count = max(floor, min(round(n*ratio), int(count*limit/max(sizes)*.94)))
        plan = grouped_delays(delays,count)
        trials = []
        notify(f"正在优化 GIF · {count} 帧 · 最多 {min(colors,palette)} 色")
        for i,path in enumerate(paths):
            if count == n and path.stat().st_size < limit:
                continue
            trial = path.with_suffix(".trial")
            budget = min(colors,palette) if path.stat().st_size >= limit else colors
            with Image.open(path) as src, trial.open("wb") as file:
                writer = GifWriter(file,budget)
                for index, duration in plan.items():
                    if cancelled():
                        return None
                    src.seek(index)
                    writer.add(src.convert("RGBA"),duration)
                writer.finish()
            sizes[i] = trial.stat().st_size
            trials.append((trial,path))
        if max(sizes) < limit:
            for trial,path in trials:
                trial.replace(path)
            return f"已优化至每张 {limit/1048576:g} MB 以内 · {count} 帧 · 时长不变"
    return f"仍有文件达到或超过 {limit/1048576:g} MB，已保留原画质导出，请使用压缩工具"
