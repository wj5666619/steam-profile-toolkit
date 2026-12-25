"""指南 GIF 预览帧生成线程。

不负责：不保存成品。
调用方：ui.pages.upload_page"""

import traceback

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.media.image.guide import build_guide_frames
from wj5666619.media.image.guide import make_cd_play_frames
from wj5666619.media.image.guide import make_guide_disc



class GuideFramesWorker(QThread):
    """后台生成指南预览帧：主线程只负责显示，缩放/拖动不再卡住。

    token 用来丢弃过期结果：用户连续操作时只有最后一次请求会被显示。
    """
    resultReady = Signal(int, object, object, object)   # token, frames, delays, disc

    def __init__(self, token, template, source, cd_image, seconds, size,
                 cover_view, disc_view, hole, ox, oy, zoom, frame_cap, bg=None):
        super().__init__()
        self.token = token
        self.template = template
        self.source = source
        self.cd_image = cd_image
        self.seconds = seconds
        self.size = size
        self.cover_view = cover_view
        self.disc_view = disc_view
        self.hole = hole
        self.ox = ox
        self.oy = oy
        self.zoom = zoom
        self.frame_cap = frame_cap
        self.bg = bg

    def run(self):
        try:
            if self.template == "cd":
                # bg alpha=0 即透明底：跳过唱片外圈灰描边，避免近白细边
                is_transparent = bool(self.bg and len(self.bg) > 3 and self.bg[3] == 0)
                frames, delays = make_cd_play_frames(
                    self.source, self.cd_image, self.seconds, size=self.size,
                    cover_view=self.cover_view, disc_view=self.disc_view,
                    frame_cap=self.frame_cap, bg=self.bg,
                    transparent=is_transparent)
                disc_out = None
            else:
                # 圆片透明输出；背景由 build_guide_frames 每帧铺静止画布，不跟着转
                disc_out = make_guide_disc(
                    self.source, self.size, hole=self.hole,
                    ox=self.ox, oy=self.oy, zoom=self.zoom, fill_bg=False)
                frames, delays = build_guide_frames(
                    disc_out, self.seconds, size=self.size,
                    frame_cap=self.frame_cap, bg=self.bg)
            self.resultReady.emit(self.token, frames, delays, disc_out)
        except Exception:
            traceback.print_exc()
            self.resultReady.emit(self.token, [], [], None)
