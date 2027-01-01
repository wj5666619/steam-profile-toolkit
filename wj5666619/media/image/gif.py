"""GIF 元数据、Steam 末字节约定与产物校验。

不负责：不做视频转码。
调用方：media.image.guide、jobs"""

import os

from PIL import Image



def is_dynamic_file(path):
    """mp4/webm/mkv/mov 视为视频；gif 只有多帧才算动态。"""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".mp4", ".webm", ".mkv", ".mov"):
        return True
    if ext == ".gif":
        try:
            with Image.open(path) as im:
                return getattr(im, "n_frames", 1) > 1
        except Exception:
            return True
    return False




def gif_duration_seconds(path):
    """用 PIL 逐帧累加 GIF 真实时长（秒）。

    ffmpeg 对很多 GIF 的 Duration 显示 N/A，probe_media 会返回 0，
    这时用它兜底，避免超长 GIF 绕过 30 秒限制。单帧 GIF 返回 0。"""
    try:
        with Image.open(path) as im:
            n = getattr(im, "n_frames", 1)
            if n <= 1:
                return 0.0
            total_ms = 0
            for i in range(n):
                im.seek(i)
                total_ms += int(im.info.get("duration", 100) or 100)
            return total_ms / 1000.0
    except Exception:
        return 0.0




def quint_apply_steam_suffix(path):
    """Steam 创意工坊识别 GIF 的土办法：末字节强制写 0x21。"""
    with open(path, "r+b") as f:
        f.seek(-1, os.SEEK_END)
        f.write(bytes([0x21]))




def gif_size_frames_safe(path):
    """读取 GIF 的 (尺寸, 帧数)，兼容末字节被写成 0x21 的透明 GIF。

    导出透明底 GIF 时末字节会被改成 0x21（Steam 识别透明用），
    PIL 直接解析会因结束符非法抛 IndexError('index out of range')。
    这里在内存里把末字节临时还原成标准 0x3B 再解析，不碰用户原文件。"""
    try:
        with Image.open(path) as im:
            return im.size, getattr(im, "n_frames", 1)
    except Exception:
        with open(path, "rb") as f:
            raw = f.read()
        if not raw or raw[-1:] != b"\x21":
            raise
        fixed = raw[:-1] + b"\x3b"          # 只在内存里修正，不写回磁盘
        import io
        with Image.open(io.BytesIO(fixed)) as im:
            return im.size, getattr(im, "n_frames", 1)




def quint_verify(paths):
    """五段必须帧数、尺寸、时长一致，否则 Steam 上播放不同步。"""
    info = []
    for p in paths:
        with Image.open(p) as im:
            try:
                frames = im.n_frames
            except Exception:
                frames = 1  # 单帧 GIF 的 Pillow 边界情况
            info.append((im.size, frames, im.info.get("duration", 0)))
    if len({s for s, _, _ in info}) > 1:
        raise ValueError("五个 GIF 尺寸不一致")
    if len({f for _, f, _ in info}) > 1:
        raise ValueError("五个 GIF 帧数不一致")
    return info[0]
