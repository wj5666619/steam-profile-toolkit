"""区域录屏：gdigrab 框选区域的无声视频录制参数与区域归一化。

不负责：选区交互（Qt 层）、录制线程；不碰 image 层。
调用方：jobs.region_record、ui.widgets.region_picker
"""
from dataclasses import dataclass


MAX_SECONDS = 30.0          # 区域录屏时长上限（秒），与五等分素材上限一致
MIN_SIDE = 16               # 选区最小边长（像素）
DEFAULT_FPS = 15


@dataclass
class Region:
    """框选区域：左上角坐标 + 宽高（桌面全局坐标）。"""

    x: int
    y: int
    w: int
    h: int

    def as_tuple(self):
        return (self.x, self.y, self.w, self.h)


def normalize_region(rect, screen_w, screen_h):
    """把拖拽得到的 (x, y, w, h) 夹到屏幕内、保底最小边长；越界部分裁剪掉。"""
    x, y, w, h = (int(v) for v in rect)
    x = max(0, x)
    y = max(0, y)
    w = max(MIN_SIDE, w)
    h = max(MIN_SIDE, h)
    w = min(w, max(1, int(screen_w) - x))
    h = min(h, max(1, int(screen_h) - y))
    return Region(x, y, w, h)


def region_record_args(region, output, seconds=MAX_SECONDS, fps=DEFAULT_FPS):
    """构造 ffmpeg gdigrab 命令：只录视频轨（``-an`` 无声），按时长上限截断。

    region: Region；output: 输出 mp4 路径。返回参数列表（不含 ffmpeg 可执行文件）。
    """
    sec = max(1.0, min(MAX_SECONDS, float(seconds)))
    fps = max(1, min(30, int(fps)))
    return [
        "-f", "gdigrab",
        "-framerate", str(fps),
        "-offset_x", str(region.x),
        "-offset_y", str(region.y),
        "-video_size", f"{region.w}x{region.h}",
        "-i", "desktop",
        "-t", f"{sec:g}",
        "-an",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
        "-y", output,
    ]
