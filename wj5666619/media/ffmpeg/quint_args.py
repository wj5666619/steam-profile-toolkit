"""一次编码切五段的 filter_complex。

不负责：不实现取景变换（只消费 geometry）。
调用方：jobs.quint_job"""

import math

from wj5666619.media.geometry import QUINT_COUNT
from wj5666619.media.geometry import QUINT_DEFAULT_VIEW
from wj5666619.media.geometry import QUINT_H
from wj5666619.media.geometry import QUINT_W
from wj5666619.media.geometry import quint_normalize_view



def quint_filter_graph(fps, scale, colors, dither, bayer, segs, clip_duration=None,
                       view=None, src_size=None):
    """
    一次 ffmpeg 调用切出 5 个 GIF 的 filter_complex。
    流程：
      fps → 按 view 贴到 770×449 舞台（可缩放 / 平移 / 旋转，空缺补黑）
          → 降级时整体缩到 cw×ch → split=5 → 各路 crop → 独立 palette
    view 默认 cover 居中裁切，与旧版逐像素一致；view 非默认时允许黑边。
    src_size 传源素材宽高，用来把缩放 / 偏移提前算成常量，避免 ffmpeg 表达式兼容问题。
    clip_duration：选区时长（秒）。必须在 filter 层用 trim 截断，
    因为输出侧 -t 只对第一个 -map 生效，后 4 段会漏切（帧数不一致）。
    """
    cw = max(1, round(QUINT_W * scale))
    ch = max(1, round(QUINT_H * scale))
    dx, dy, zoom, angle = quint_normalize_view(view or QUINT_DEFAULT_VIEW)
    src_w, src_h = src_size or (QUINT_W, QUINT_H)
    ratio = max(QUINT_W / max(1, src_w), QUINT_H / max(1, src_h)) * zoom
    # 向上取偶数：保证缩放后至少铺满舞台；用 round 会在 .5 时往下舍，默认 view 漏 1px 黑边
    sw = max(2, math.ceil(src_w * ratio / 2) * 2)
    sh = max(2, math.ceil(src_h * ratio / 2) * 2)
    # 与 quint_stage_image 同一套居中公式，保证预览 / 静态 / 动态三处对齐
    px = -((sw - QUINT_W) // 2) + round(dx)
    py = -((sh - QUINT_H) // 2) + round(dy)

    # trim 放在 fps 之后、split 之前，对 5 路统一生效；setpts 重置时间戳避免首帧偏移
    trim = f"trim=duration={clip_duration:.3f},setpts=PTS-STARTPTS," if clip_duration else ""
    is_default = (abs(dx) < 1e-9 and abs(dy) < 1e-9 and
                  abs(zoom - 1.0) < 1e-9 and abs(angle) < 1e-9)
    if is_default:
        # 默认取景完全沿用老链路：不引入 overlay / 重采样，保证既有输出零回归
        head = (f"[0:v]fps={fps},{trim}"
                f"scale={cw}:{ch}:force_original_aspect_ratio=increase,"
                f"crop={cw}:{ch},setsar=1,split={QUINT_COUNT}")
    else:
        head = (f"[0:v]fps={fps},{trim}"
                f"scale={sw}:{sh}:flags=lanczos,setsar=1[quint_src];"
                # 黑底必须 rgba：默认 yuv420p 会把奇数高 449 压成 448，导致段高错 1px
                f"color=c=black:s={QUINT_W}x{QUINT_H}:r={fps},format=rgba[quint_bg];"
                f"[quint_bg][quint_src]overlay=x={px}:y={py}:shortest=1")
        if angle:
            head += f",rotate=a={math.radians(angle):.6f}:ow={QUINT_W}:oh={QUINT_H}:c=black"
        if scale != 1.0:
            head += f",scale={cw}:{ch}:flags=lanczos"
        # rgba 直送 palettegen 会把奇数高 449 压成 448；转 rgb24 后 GIF 保持原尺寸
        head += f",format=rgb24,setsar=1,split={QUINT_COUNT}"
    head += "".join(f"[src{i}]" for i in range(QUINT_COUNT)) + ";"

    if dither == "bayer":
        use = f"paletteuse=dither=bayer:bayer_scale={bayer}:diff_mode=rectangle"
    elif dither == "none":
        use = "paletteuse=dither=none:diff_mode=rectangle"
    else:
        use = "paletteuse=dither=sierra2_4a:diff_mode=rectangle"

    parts = []
    for i, (x, y, sw, sh) in enumerate(segs):
        parts.append(
            f"[src{i}]crop={sw}:{sh}:{x}:{y},split=2[a{i}][b{i}];"
            f"[a{i}]palettegen=max_colors={colors}:stats_mode=diff[p{i}];"
            f"[b{i}][p{i}]{use}[o{i}]")
    return head + ";".join(parts), cw, ch




def quint_build_args(path, fps, scale, colors, dither, bayer, segs, outputs,
                     start=0.0, end=None, view=None, src_size=None):
    """输入可以是视频/动态 GIF；静态图走 Pillow 分支，不调用这里。
    start/end 为入点出点（秒），用 -ss/-t 只截取选区后再切 5 段。
    view / src_size 控制手动取景，详见 quint_stage_image。"""
    clip_dur = (end - start) if (end is not None and end > start) else None
    graph, _, _ = quint_filter_graph(fps, scale, colors, dither, bayer, segs,
                                     clip_dur, view, src_size)
    head = []
    if start and start > 0:
        head += ["-ss", f"{start:.3f}"]   # 输入 seek 定位起点
    head += ["-i", path]
    # 注意：绝不能用输出侧 -t —— 它只对第一个 -map 生效，后 4 段会漏切。
    # 时长截断交给 filter graph 里的 trim，对 5 路统一生效。
    args = head + ["-filter_complex", graph, "-an"]
    for i, out in enumerate(outputs):
        args += ["-map", f"[o{i}]", "-loop", "0", "-y", out]
    return args
