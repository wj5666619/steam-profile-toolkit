"""动画小工具：GIF 抽帧、往返循环、变速。

纯 Pillow 实现，不依赖 Qt、不调用 ffmpeg（遵守 media/image 与 media/ffmpeg
互不 import 的分层）。视频抽帧不在本模块，由调用方按 ffmpeg 链路处理。

调用方：jobs、ui.pages.gif_page
"""
import io
import os

from PIL import Image

from wj5666619.media.image.template_gif import GifWriter


MAX_FRAMES = 10000


def _load_gif(path):
    """打开 GIF；Steam 透明产物末字节被写成 0x21，这里在内存内还原成标准
    结束符 0x3B 再解析，不碰用户原文件。"""
    with open(path, "rb") as f:
        raw = f.read()
    if raw and raw[-1:] == b"!":
        return Image.open(io.BytesIO(raw[:-1] + b";"))
    return Image.open(path)


def read_frames(path, cancelled=None):
    """读取 GIF 全部帧。

    返回 [(RGBA Image, delay_ms), ...]；帧内像素已拷贝，可安全离开文件句柄。
    """
    frames = []
    with _load_gif(path) as im:
        n = getattr(im, "n_frames", 1)
        if n > MAX_FRAMES:
            raise ValueError("动画帧数过多，请先裁短")
        for i in range(n):
            if cancelled and cancelled():
                raise ValueError("已取消")
            im.seek(i)
            delay = max(10, int(im.info.get("duration", 100) or 100))
            frames.append((im.convert("RGBA"), delay))
    if not frames:
        raise ValueError("未读取到有效帧")
    return frames


def _save_gif(frames, dest, colors=256):
    with open(dest, "wb") as f:
        writer = GifWriter(f, colors)
        for image, delay in frames:
            writer.add(image, delay)
        writer.finish()


def boomerang(src, dest, cancelled=None, colors=256):
    """往返循环：正放 + 倒放，首尾帧不重复，循环接缝无缝。

    返回合成后的帧数。
    """
    frames = read_frames(src, cancelled)
    if len(frames) < 2:
        raise ValueError("往返循环至少需要 2 帧")
    # [A,B,C,D] → 反向去掉末帧与首帧，得到 [C,B]，整体 [A,B,C,D,C,B]
    backward = frames[-2:0:-1]
    _save_gif(frames + backward, dest, colors)
    return len(frames) + len(backward)


def change_speed(src, dest, factor, cancelled=None, colors=256):
    """变速：factor>1 加速（延迟缩短），factor<1 减速（延迟拉长）。

    帧数与画面不变，仅按倍率重排每帧显示时长。返回合成后的帧数。
    """
    factor = float(factor)
    if factor <= 0:
        raise ValueError("速度倍率必须大于 0")
    frames = read_frames(src, cancelled)
    out = [(image, max(10, round(delay / factor))) for image, delay in frames]
    _save_gif(out, dest, colors)
    return len(out)


def extract_gif_frames(src, outdir, cancelled=None, prefix="frame"):
    """把 GIF 逐帧导出为 PNG 序列。

    返回导出的帧路径列表。
    """
    frames = read_frames(src, cancelled)
    os.makedirs(outdir, exist_ok=True)
    saved = []
    for i, (image, _) in enumerate(frames):
        if cancelled and cancelled():
            raise ValueError("已取消")
        path = os.path.join(outdir, f"{prefix}_{i + 1:04d}.png")
        image.save(path)
        saved.append(path)
    return saved


def _is_gif(path):
    return os.path.splitext(path)[1].lower() == ".gif"


def _read_still(path):
    """静态图片单帧；像素拷贝可安全离开句柄。"""
    with Image.open(path) as im:
        return im.convert("RGBA").copy()


def _read_media_frames(path, cancelled=None):
    """GIF 出多帧，其余静态图出单帧。"""
    if _is_gif(path):
        return read_frames(path, cancelled)
    return [(_read_still(path), 100)]


def _unify_canvas(frames):
    """把各帧居中贴到统一画布（最大宽高，透明底），保证尺寸一致可编码。"""
    w = max(im.width for im, _ in frames)
    h = max(im.height for im, _ in frames)
    out = []
    for im, delay in frames:
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
        out.append((canvas, delay))
    return out


def merge_gifs(paths, dest, cancelled=None, colors=256):
    """按顺序把多个 GIF / 图片串联合并成一条动画。

    各素材帧保留原延迟；尺寸不齐时以最大宽高为画布居中拼接。返回合并后帧数。
    """
    paths = [p for p in paths if p]
    if not paths:
        raise ValueError("未选择要合并的素材")
    merged = []
    for path in paths:
        if cancelled and cancelled():
            raise ValueError("已取消")
        merged.extend(_read_media_frames(path, cancelled))
    if len(merged) > MAX_FRAMES:
        raise ValueError("合并后帧数过多，请先裁短素材")
    merged = _unify_canvas(merged)
    _save_gif(merged, dest, colors)
    return len(merged)


def reverse_gif(src, dest, cancelled=None, colors=256):
    """纯倒放：帧序整体反转，每帧延迟保留。返回帧数。"""
    frames = read_frames(src, cancelled)
    if len(frames) < 2:
        raise ValueError("倒放至少需要 2 帧")
    _save_gif(list(reversed(frames)), dest, colors)
    return len(frames)


def mirror_gif(src, dest, direction="horizontal", cancelled=None, colors=256):
    """逐帧镜像：horizontal 左右翻转，vertical 上下翻转。返回帧数。"""
    frames = read_frames(src, cancelled)
    op = Image.FLIP_LEFT_RIGHT if direction == "horizontal" else Image.FLIP_TOP_BOTTOM
    out = [(im.transpose(op), delay) for im, delay in frames]
    _save_gif(out, dest, colors)
    return len(out)


def seamless_loop(src, dest, overlap=0.2, cancelled=None, colors=256):
    """首尾交叉淡化，让 GIF 循环时无明显接缝。

    overlap 为参与淡化的首尾帧占比（0.1~0.5）。前若干帧与对应尾段帧按
    线性 alpha 混合，使首帧衔接尾段；帧数与原片一致。返回帧数。
    """
    frames = read_frames(src, cancelled)
    n = len(frames)
    if n < 3:
        raise ValueError("无缝循环至少需要 3 帧")
    frames = _unify_canvas(frames)
    k = max(1, min(n - 1, int(round(n * max(0.1, min(0.5, float(overlap)))))))
    out = []
    for i, (im, delay) in enumerate(frames):
        if i < k:
            tail = frames[n - k + i][0]
            alpha = i / (k - 1) if k > 1 else 1.0
            mixed = Image.blend(tail, im, alpha)
            out.append((mixed, delay))
        else:
            out.append((im, delay))
    _save_gif(out, dest, colors)
    return len(out)

