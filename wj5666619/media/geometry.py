"""五等分/裁切规格与取景的唯一数学源：零第三方依赖。

不负责：不画像素、不调 ffmpeg。
调用方：media.image、media.ffmpeg"""

import math


FIXED_CFG = {
    "left": 465,
    "right": 50,
    "top_y": 256,
    "avatar_x": 462,
    "avatar_y": 36,
    "long_h": 2000,
    "repeat_h": 950,
}



SLICE_INFO = [
    ("middle", "Artwork_Middle.png", "#ff4d4f"),
    ("right", "Artwork_Right_Top.png", "#1890ff"),
    ("featured", "Artwork_Featured.png", "#52c41a"),
    ("avatar", "Avatar.png", "#faad14"),
]



# ---- 五等分（SteamVideoCut 逆向参数，五个并排艺术作品展柜）----
# 画布固定 770×449，段宽 150，段间 5px 黑缝：5*150 + 4*5 = 770
QUINT_W, QUINT_H = 770, 449


QUINT_COUNT, QUINT_GAP = 5, 5


QUINT_SEG_W = (QUINT_W - QUINT_GAP * (QUINT_COUNT - 1)) // QUINT_COUNT  # 150


QUINT_MAX_BYTES = 5 * 1024 * 1024  # Steam 创意工坊单文件上限 5MB


# 五等分导入上限：动态素材（视频 / GIF）超过 30 秒直接拒绝。
# 太长会让 5 路 trim + 缩略图抽帧极慢甚至卡死，从入口拦住。
# 静态图片没有时长概念，不受此限制。
QUINT_MAX_DURATION = 30.0



# 压缩降级序列：先保尺寸砍颜色，全都不行才逐级缩尺寸（scale）
# (scale, colors, dither, bayer_scale)
QUINT_ATTEMPTS = [
    (1.00, 256, "sierra2_4a", 0), (1.00, 192, "sierra2_4a", 0),
    (1.00, 128, "sierra2_4a", 0), (1.00, 96, "bayer", 3),
    (1.00, 64, "bayer", 4), (1.00, 48, "bayer", 5),
    (1.00, 32, "bayer", 5), (1.00, 24, "none", 0),
    (1.00, 16, "none", 0),
    (0.95, 256, "sierra2_4a", 0), (0.90, 192, "sierra2_4a", 0),
    (0.85, 128, "bayer", 3), (0.80, 96, "bayer", 4),
    (0.75, 64, "bayer", 5), (0.70, 48, "bayer", 5),
    (0.60, 32, "none", 0), (0.50, 16, "none", 0),
]




# ---------------------------------------------------------------- 五等分算法 ----
# 手动取景 view = (dx, dy, zoom, angle)，默认 (0,0,1,0) 与旧版 cover 居中裁切完全一致。
#   dx / dy ：在 770×449 舞台坐标内平移（右 / 下为正），画面移出边界就露黑边
#   zoom    ：相对 cover 的倍数；1.0 铺满，<1 缩小露黑边，>1 放大裁掉更多
#   angle   ：顺时针旋转角度；旋转后四角空缺补黑
QUINT_DEFAULT_VIEW = (0, 0, 1.0, 0.0)




def quint_normalize_view(view):
    """把外部传入的取景参数收敛成合法的 (dx, dy, zoom, angle)。"""
    try:
        dx, dy, zoom, angle = view
        dx, dy = float(dx), float(dy)
        zoom = max(0.2, min(4.0, float(zoom)))
        angle = float(angle) % 360.0
        if angle > 180.0:
            angle -= 360.0
        return (dx, dy, zoom, angle)
    except Exception:
        return QUINT_DEFAULT_VIEW




def quint_segments(scale=1.0):
    """返回 5 段的 (x, y, w, h)；小尺寸降级时整体等比缩小，黑缝也缩。"""
    sw = max(1, round(QUINT_SEG_W * scale))
    h = max(1, round(QUINT_H * scale))
    gap = max(1, round(QUINT_GAP * scale))
    return [(i * (sw + gap), 0, sw, h) for i in range(QUINT_COUNT)]




def is_repeating(w, h):
    return w == h == 512




def source_size(w, h, repeating):
    if repeating:
        return w * math.ceil(1000 / w), h * math.ceil(2000 / h)
    return w, h




def crop_box(src_w, src_h, x, y, w, h):
    """严格对应官方 cropBox()，返回 (sx, sy, sw, sh, virt_w, virt_h)。"""
    repeating = is_repeating(src_w, src_h)
    vw, vh = source_size(src_w, src_h, repeating)
    rx = x if x >= 0 else x + src_w
    ry = y if y >= 0 else y + src_h
    a = h if h + y <= vh else vh - y
    sx, sy = max(0, rx), max(0, ry)
    sx2, sy2 = min(vw, rx + w), min(vh, ry + a)
    if sx2 <= sx or sy2 <= sy:
        return None
    return sx, sy, sx2 - sx, sy2 - sy, vw, vh




def calc_specs(w, h, cfg=FIXED_CFG):
    """按官方算法生成四种切片的固定参数。"""
    n = w // 2
    body_h = cfg["repeat_h"] if is_repeating(w, h) else cfg["long_h"]
    return [
        ("middle", "Artwork_Middle.png", n - cfg["left"], cfg["top_y"], 506, body_h),
        ("right", "Artwork_Right_Top.png", n + cfg["right"], cfg["top_y"], 100, body_h),
        ("featured", "Artwork_Featured.png", n - cfg["left"], cfg["top_y"], 630, body_h),
        ("avatar", "Avatar.png", n - cfg["avatar_x"], cfg["avatar_y"], 164, 164),
    ]


# -------------------------------------------------- 动图后期：帧索引映射 ----
# 只做「输出帧序列对应哪些源帧」的算术，不碰像素、不碰 ffmpeg；
# image 层与 ffmpeg 层都按同一份索引取帧，保证预览与输出一致。


def reverse_indices(n):
    """倒放：返回 [n-1, n-2, …, 0]；n<=0 返回空列表。"""
    n = int(n)
    if n <= 0:
        return []
    return list(range(n - 1, -1, -1))


def subsample_indices(n, step):
    """等间隔抽帧：返回 [0, step, 2·step, …]；step<=1 时全取。"""
    n = int(n)
    if n <= 0:
        return []
    step = int(step)
    if step <= 1:
        return list(range(n))
    return list(range(0, n, step))


def speed_indices(n, speed):
    """按播放速度映射源帧索引。

    speed>1 加速：按 1/speed 抽帧；0<speed<1 减速：每帧重复 round(1/speed) 次；
    speed<=0 视为 1（不减速也不加速）。返回输出帧对应的源帧索引列表。
    """
    n = int(n)
    if n <= 0:
        return []
    speed = float(speed)
    if speed <= 0:
        return list(range(n))
    if speed >= 1:
        step = max(1, int(round(speed)))
        return list(range(0, n, step))
    repeat = max(1, int(round(1.0 / speed)))
    out = []
    for i in range(n):
        out.extend([i] * repeat)
    return out


# -------------------------------------------------- 排版：网格单元格 ----
def grid_cells(count, cols, gap, container_w, container_h):
    """把 count 个格子按 cols 列等距排进容器，返回 [(x, y, w, h), …]。

    列宽 = (容器宽 − gap·(cols−1)) / cols，行高同理；格间留 gap 像素。
    count<=0 返回空；非法尺寸退化为单格铺满容器。
    """
    count = max(0, int(count))
    if count == 0:
        return []
    cols = min(max(1, int(cols)), count)
    gap = max(0, int(gap))
    rows = math.ceil(count / cols)
    cw = max(1, (int(container_w) - gap * (cols - 1)) // cols)
    ch = max(1, (int(container_h) - gap * (rows - 1)) // rows)
    cells = []
    for i in range(count):
        r, c = divmod(i, cols)
        cells.append((c * (cw + gap), r * (ch + gap), cw, ch))
    return cells


# -------------------------------------------------- 独立展柜画幅预设 ----
# 与主页背景 4 切片（calc_specs）相互独立：这里描述单幅 / 多格展柜的目标画幅，
# 供后续独立展柜编辑器的画布、裁切与预览共用同一份尺寸。
SHOWCASE_PRESETS = {
    "single": {"name": "单幅 16:9", "w": 630, "h": 354, "cols": 1},
    "grid2x2": {"name": "四格 2×2", "w": 245, "h": 245, "cols": 2},
    "screenshot": {"name": "截图 16:9", "w": 638, "h": 354, "cols": 1},
}


def cover_rect(src_w, src_h, target_w, target_h):
    """源图上居中 cover 裁剪到目标比例的矩形。

    返回 (x, y, w, h)，坐标在源图坐标系内；比例不符时裁掉较长方向两侧。
    非法尺寸退化为整幅。
    """
    src_w, src_h = int(src_w), int(src_h)
    target_w, target_h = int(target_w), int(target_h)
    if src_w <= 0 or src_h <= 0 or target_w <= 0 or target_h <= 0:
        return 0, 0, src_w, src_h
    if src_w * target_h > src_h * target_w:
        h = src_h
        w = round(src_h * target_w / target_h)
    else:
        w = src_w
        h = round(src_w * target_h / target_w)
    x = (src_w - w) // 2
    y = (src_h - h) // 2
    return x, y, w, h
