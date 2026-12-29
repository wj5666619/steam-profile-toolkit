"""视频动效参数构造：倒放 / 变速 / 淡入淡出 / 推拉缩放，纯参数不执行。

不负责：不跑 ffmpeg（见 run.run_ffmpeg）、不取帧时长（见 probe）。
调用方：jobs 动效 worker。
"""

FORMATS = ("mp4", "webm", "gif")


def _video_tail(fmt):
    if fmt == "webm":
        return ["-b:v", "0", "-crf", "30", "-row-mt", "1"]
    if fmt == "gif":
        return []
    return ["-c:v", "libx264", "-crf", "5"]


def _apply(args, vf, fmt, output):
    """把滤镜链接到输入上，按输出格式补编码参数。"""
    if fmt == "gif":
        gf = (vf + ",split[a][b];"
              "[a]palettegen=stats_mode=diff[p];"
              "[b][p]paletteuse=dither=sierra2_4a")
        args += ["-vf", gf, "-gifflags", "+offsetting+transdiff"]
    else:
        args += ["-vf", vf] + _video_tail(fmt)
    return args + ["-an", "-y", output]


def reverse_args(path, output, fmt="mp4"):
    """整段反向播放。"""
    return _apply(["-i", path], "reverse", fmt, output)


def speed_args(path, output, factor=1.0, fmt="mp4"):
    """变速：factor>1 快放，<1 慢放。setpts 倍率。"""
    factor = max(0.05, min(8.0, float(factor)))
    vf = f"setpts=PTS/{factor:g}"
    return _apply(["-i", path], vf, fmt, output)


def fade_args(path, output, *, fade_in=True, fade_out=True,
              in_dur=0.5, out_dur=0.5, duration=0.0, fmt="mp4"):
    """淡入 / 淡出。duration 为源片长（秒），用于定位淡出起点。"""
    vfs = []
    if fade_in:
        vfs.append(f"fade=t=in:st=0:d={max(0.1, float(in_dur)):g}")
    if fade_out and duration > 0:
        start = max(0.0, duration - max(0.1, float(out_dur)))
        vfs.append(f"fade=t=out:st={start:g}:d={max(0.1, float(out_dur)):g}")
    vf = ",".join(vfs) if vfs else "null"
    return _apply(["-i", path], vf, fmt, output)


def zoom_args(path, output, direction="in", zoom=1.5,
              width=0, height=0, fmt="mp4"):
    """推拉缩放：direction=in 缓慢放大，out 缓慢缩小。宽高须取源片实测值。"""
    zoom = max(1.0, min(3.0, float(zoom)))
    if direction == "out":
        z = f"if(eq(on,0),{zoom:g},max(1.0,zoom-0.01))"
    else:
        z = f"min(zoom+0.0015,{zoom:g})"
    size = f"{int(width)}x{int(height)}" if width and height else "1280x720"
    vf = (f"zoompan=z='{z}':d=1:x='iw/2-(iw/zoom/2)':"
          f"y='ih/2-(ih/zoom/2)':s={size}")
    return _apply(["-i", path], vf, fmt, output)


def flip_args(path, output, direction="h", fmt="mp4"):
    """镜像翻转：direction=h 左右，v 上下。"""
    vf = "hflip" if direction != "v" else "vflip"
    return _apply(["-i", path], vf, fmt, output)


def rotate_args(path, output, angle=0.0, fmt="mp4"):
    """固定角度倾斜：angle 度，逆时针为正，黑边自动补全。"""
    angle = max(-45.0, min(45.0, float(angle)))
    vf = f"rotate={angle:g}*PI/180:c=black"
    return _apply(["-i", path], vf, fmt, output)


_XFADE_TRANSITIONS = (
    "fade", "wipeleft", "wiperight", "slideleft", "slideright",
    "circlecrop", "dissolve", "zoom", "fadeblack",
)


def xfade_args(src_a, src_b, output, *, transition="fade",
               offset=0.0, duration=0.5, fmt="mp4"):
    """两段视频交叉转场：A 段在 offset 处与 B 段淡化衔接。

    offset 为转场起点（秒，相对 A 段）；duration 转场时长。
    transition 取值见 _XFADE_TRANSITIONS。返回 ffmpeg 参数列表。
    """
    if transition not in _XFADE_TRANSITIONS:
        transition = "fade"
    duration = max(0.1, min(5.0, float(duration)))
    offset = max(0.0, float(offset))
    fc = (f"[0:v][1:v]xfade=transition={transition}:"
          f"duration={duration:g}:offset={offset:g}[v]")
    args = ["-i", src_a, "-i", src_b, "-filter_complex", fc, "-map", "[v]"]
    if fmt == "gif":
        args += ["-gifflags", "+offsetting+transdiff"]
    else:
        args += _video_tail(fmt)
    return args + ["-an", "-y", output]
