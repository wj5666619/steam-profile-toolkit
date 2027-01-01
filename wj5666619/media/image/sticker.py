"""贴图图层与按时间合成。

不负责：不涉及舞台取景。
调用方：jobs.crop_job、ui.widgets"""

import os

from PIL import Image



# ---------------------------------------------------------------- 贴图图层 ----
class StickerLayer:
    """一个自定义贴图图层。坐标/尺寸一律用背景原图像素（逻辑坐标），
    与遮罩同一套换算，预览缩放不影响切割落点。
    rect = (x, y, w, h)；frames/delays 保存 GIF 各帧（静态图只有 1 帧）。"""
    def __init__(self, path, x, y, w, h, frames, delays, rot=0.0):
        self.path = path
        self.name = os.path.basename(path)
        self.x, self.y, self.w, self.h = float(x), float(y), float(w), float(h)
        self.frames = frames                 # list[PIL.Image RGBA]
        self.delays = delays                 # list[int] 毫秒
        self.visible = True
        # 旋转角（度，顺时针为正，与 QPainter.rotate 一致）；绕贴图框中心旋转
        self.rot = float(rot)

    @property
    def is_animated(self):
        return len(self.frames) > 1

    def frame_at(self, elapsed_ms):
        """按时间取当前帧（GIF 按自身帧时长循环）。"""
        if not self.frames:
            return None
        if len(self.frames) == 1:
            return self.frames[0]
        total = sum(self.delays) or 1
        t = elapsed_ms % total
        acc = 0
        for fr, d in zip(self.frames, self.delays):
            acc += d
            if t < acc:
                return fr
        return self.frames[-1]

    def as_dict(self):
        return {"path": self.path, "x": self.x, "y": self.y,
                "w": self.w, "h": self.h, "visible": self.visible,
                "rot": self.rot}




def load_sticker_frames(path, max_frames=1200):
    """解码贴图为 RGBA 帧序列 + 每帧毫秒。静态图返回单帧。
    限制 max_frames 防止超大 GIF 占爆内存。"""
    frames, delays = [], []
    try:
        with Image.open(path) as im:
            n = getattr(im, "n_frames", 1)
            for i in range(min(n, max_frames)):
                im.seek(i)
                frames.append(im.convert("RGBA").copy())
                delays.append(max(10, int(im.info.get("duration", 100) or 100)))
    except Exception:
        frames, delays = [], []
    if not frames:
        return [], []
    return frames, delays




def make_sticker(path, bg_w, bg_h):
    """新建图层：按原图 20% 宽等比放置到正中偏上，尺寸不超过背景。"""
    frames, delays = load_sticker_frames(path)
    if not frames:
        raise ValueError("无法打开贴图：" + path)
    fw, fh = frames[0].size
    maxw = max(32, int(bg_w * 0.22))
    scale = min(1.0, maxw / fw, max(1, bg_h) / fh)
    w, h = max(1, int(fw * scale)), max(1, int(fh * scale))
    x = (bg_w - w) // 2
    y = max(0, int(bg_h * 0.18))
    return StickerLayer(path, x, y, w, h, frames, delays)




def compose_stickers(bg, stickers, elapsed_ms):
    """把图层按 z 顺序（list 顺序，后者在上）合成到背景 RGBA 图上。
    返回新的 RGBA Image；无图层时原样返回 bg。"""
    if not stickers:
        return bg
    out = bg.convert("RGBA").copy()
    for st in stickers:
        if not getattr(st, "visible", True):
            continue
        fr = st.frame_at(elapsed_ms)
        if fr is None:
            continue
        tw, th = max(1, int(st.w)), max(1, int(st.h))
        try:
            tile = fr.resize((tw, th), Image.LANCZOS)
            px, py = int(round(st.x)), int(round(st.y))
            rot = getattr(st, "rot", 0.0)
            if rot:
                # PIL 正角是逆时针，Qt/ffmpeg 正角是顺时针 → 取负保持一致。
                # expand=True 让旋转后的四角不被裁掉，再按框中心贴回原位。
                tile = tile.rotate(-rot, resample=Image.BICUBIC, expand=True)
                px = int(round(st.x + (tw - tile.width) / 2.0))
                py = int(round(st.y + (th - tile.height) / 2.0))
            out.alpha_composite(tile, (px, py))
        except Exception:
            pass
    return out
