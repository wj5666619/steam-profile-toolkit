"""裁切与转 GIF 的参数构造。

不负责：不推导取景数学（见 geometry）。
调用方：jobs"""

import math



def build_video_args(path, x, y, w, h, fmt, output, stickers=None, base_w=0):
    """背景切割的转码参数（保持官方 crop 滤镜）。

    stickers: 贴图图层列表（可为 None）。有贴图时改用 filter_complex：
      背景先 scale 到 1920 宽，再按逻辑坐标 overlay 各贴图（GIF 用
      -stream_loop -1 循环、帧率对齐背景，静态图直接铺），最后 crop。
    base_w: 贴图逻辑坐标所基于的背景原始宽度；背景被 scale 到 1920 时
      贴图坐标/尺寸要按 1920/base_w 同步缩放，保证与预览落点一致。
    """
    stickers = [s for s in (stickers or []) if getattr(s, "visible", True)]
    if not stickers:
        # 逗号在 ffmpeg 滤镜表达式里必须转义，否则会被当成 filter 分隔符
        vf = (f"scale='min(iw\\,1920)':-2,"
              f"crop={w}:min(ih-{y}\\,{h}):{x}:{y}")
        if fmt == "mp4":
            args = ["-i", path, "-vf", vf + ",format=yuv420p",
                    "-c:v", "libx264", "-crf", "5"]
        elif fmt == "webm":
            args = ["-i", path, "-vf", vf,
                    "-b:v", "0", "-crf", "30", "-row-mt", "1"]
        else:  # gif
            gf = (vf + ",split[a][b];"
                  "[a]palettegen=stats_mode=diff[p];"
                  "[b][p]paletteuse=dither=sierra2_4a")
            args = ["-i", path, "-vf", gf]
        return args + ["-an", "-y", output]

    # ---- 有贴图：filter_complex 多输入叠加 ----
    # 背景滤镜是 scale='min(iw,1920)':-2：只有宽于 1920 才会缩小，
    # 小于 1920 保持原尺寸。贴图坐标按同样的实际缩放到 1920 封顶计算。
    k = (min(base_w, 1920) / base_w) if base_w > 0 else 1.0
    args = ["-i", path]
    for st in stickers:
        if st.is_animated:
            # GIF 循环播放，不等它自己那点时长就停
            args += ["-stream_loop", "-1"]
        else:
            # 静态图也做成无限流，否则 overlay 只显示一帧就消失
            args += ["-loop", "1"]
        args += ["-i", st.path]

    # 背景先缩放到 1920（与原 build_video_args 的 scale 一致）
    graph = ["[0:v]scale='min(iw\\,1920)':-2[base]"]
    cur = "base"
    for i, st in enumerate(stickers):
        sx = max(1, int(round(st.x * k)))
        sy = max(1, int(round(st.y * k)))
        sw = max(2, int(round(st.w * k)))
        sh = max(2, int(round(st.h * k)))
        inp = i + 1
        # scale 到目标尺寸；fps=30 统一帧率，让 GIF/静帧都能稳定 overlay
        chain = f"[{inp}:v]fps=30,scale={sw}:{sh},format=rgba"
        ovx, ovy = sx, sy
        rot = getattr(st, "rot", 0.0)
        if rot:
            # 旋转后外接矩形变大，先 pad 成 rw×rh 的透明画布再整体旋转，
            # 这样四角不会被裁；overlay 位置回退半个增量，保持框中心不变。
            a = math.radians(rot)
            rw = int(math.ceil(abs(sw * math.cos(a)) + abs(sh * math.sin(a)) - 1e-9))
            rh = int(math.ceil(abs(sw * math.sin(a)) + abs(sh * math.cos(a)) - 1e-9))
            # pad 只能放大画布，不能缩小；先把原图居中放进外接圆方形画布，
            # 旋转后再 crop 回真实包围盒 rw×rh（任何角度都不会裁掉四角）。
            diag = int(math.ceil(math.hypot(sw, sh))) + 2
            padx, pady = (diag - sw) // 2, (diag - sh) // 2
            chain += (f",pad={diag}:{diag}:{padx}:{pady}:color=black@0"
                      f",rotate={rot:.4f}*PI/180:c=none"
                      f",crop={rw}:{rh}:{(diag - rw) // 2}:{(diag - rh) // 2}")
            ovx, ovy = sx - (rw - sw) // 2, sy - (rh - sh) // 2
        graph.append(chain + f"[s{i}]")
        nxt = f"mix{i}"
        # 贴图输入是无限流（GIF stream_loop / 图片 loop），
        # shortest=1 让有限长的背景视频播完即停，贴图循环正好铺满全程。
        graph.append(f"[{cur}][s{i}]overlay={ovx}:{ovy}:shortest=1[{nxt}]")
        cur = nxt

    crop = f"[{cur}]crop={w}:min(ih-{y}\\,{h}):{x}:{y}"
    if fmt == "mp4":
        graph.append(crop + ",format=yuv420p[vout]")
        tail = ["-map", "[vout]", "-c:v", "libx264", "-crf", "5"]
    elif fmt == "webm":
        graph.append(crop + "[vout]")
        tail = ["-map", "[vout]", "-b:v", "0", "-crf", "30", "-row-mt", "1"]
    else:  # gif：叠加后整体做调色板
        graph.append(crop + ",split[a][b];"
                     "[a]palettegen=stats_mode=diff[p];"
                     "[b][p]paletteuse=dither=sierra2_4a[vout]")
        tail = ["-map", "[vout]"]
    args += ["-filter_complex", ";".join(graph)] + tail
    return args + ["-an", "-y", output]




def build_gif_args(path, output, fps, colors):
    """GIF 工具参数：只改帧率和颜色数，绝不缩放，尺寸原样保留。"""
    # fps <= 0 表示保持原帧率，不加 fps 滤镜。整条链不做 scale，尺寸原样保留。
    head = f"fps={fps}," if fps > 0 else ""
    vf = (f"{head}split[a][b];"
          f"[a]palettegen=max_colors={colors}:stats_mode=diff[p];"
          f"[b][p]paletteuse=dither=sierra2_4a")
    return ["-i", path, "-vf", vf, "-an", "-y", output]


def extreme_gif_filters(fps, *, preserve_alpha):
    """保持画布和选定帧率。固定色表不支持透明，仅用于普通视频。"""
    head = f"fps={fps}," if fps > 0 else ""
    if not preserve_alpha:
        yield "固定色表", head + "format=bgr8"
    for colors in (128, 64):
        yield f"{colors} 色无抖动", (
            f"{head}split[a][b];"
            f"[a]palettegen=max_colors={colors}:stats_mode=full[p];"
            "[b][p]paletteuse=dither=none:diff_mode=rectangle"
        )


def build_extreme_gif_args(path, output, filters):
    return ["-i", path, "-vf", filters, "-gifflags", "+offsetting+transdiff",
            "-an", "-y", output]
