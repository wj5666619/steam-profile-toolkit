"""上传指南的唱片/CD 动画与 GIF 保存。

不负责：不负责上传。
调用方：jobs.guide_job、ui.pages.upload_page"""

from PIL import Image
from PIL import ImageDraw
from PIL import ImageFilter
from PIL import ImageOps

from wj5666619.media.image.gif import quint_apply_steam_suffix



# ---------------------------------------------------------------- 上传指南 ----
GUIDE_GIF_SIZE = 160          # 指南 GIF 默认输出尺寸（正方形边长）

# 指南展柜可选的正方形边长档位（A×A 对称尺寸，不再锁死 160）。
GUIDE_SIDE_CHOICES = (160, 184, 256, 320)


def guide_side(value, default=GUIDE_GIF_SIZE):
    """把边长归一化到候选正方形档位；非法/越界值就近选档，都失败回退默认 160。"""
    try:
        v = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    if not GUIDE_SIDE_CHOICES:
        return default
    if v in GUIDE_SIDE_CHOICES:
        return v
    return min(GUIDE_SIDE_CHOICES, key=lambda s: abs(s - v))


GUIDE_PREVIEW_SIZE = 480      # 预览帧尺寸：预览窗 320 的 1.5 倍，直接从原图渲染保清晰


GUIDE_FAST_SIZE = 320         # 拖动定格按预览窗原生尺寸渲染，不浪费超采样时间


GUIDE_PREVIEW_FRAME_CAP = 60  # 预览最多 60 帧；导出仍按 40ms 满帧生成，互不拖累


GUIDE_SS = 4                  # 圆形遮罩超采样倍数：边缘抗锯齿，缩回后不发毛




def render_plain_guide(image, size, bg):
    """Center the complete image on the square guide canvas."""
    fitted = ImageOps.contain(image.convert("RGBA"), (size, size), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), bg)
    canvas.alpha_composite(fitted, ((size - fitted.width) // 2, (size - fitted.height) // 2))
    return canvas


def make_guide_disc(image, size=GUIDE_PREVIEW_SIZE, hole=True,
                    ox=0.0, oy=0.0, zoom=1.0, ss=None, bg=None, fill_bg=True):
    """形状层：按取景参数在原图上框一块正方形 → 圆形遮罩 → 唱片。

    bg：背景 RGBA，None=黑底；透明底传 (0,0,0,0)。返回值始终保留 alpha。
    fill_bg=True：圆外直接填 bg（定格/静态预览用）；
    fill_bg=False：圆外透明，只输出透明圆片，背景交给 build_guide_frames 每帧铺，
                   这样旋转时只有圆片转、背景保持不动（与 CD 模板一致）。

    取景模型（保证圆内始终填满、不露黑边）：
      取景框边长 side = min(w,h) / zoom，zoom∈[1,4]，越大画面越放大；
      框中心 cx = w/2 + ox*(w-side)/2，oy 同理，ox/oy∈[-1,1]；
      ox=±1 时框正好贴住原图左右边界，因此永远不会越界露黑。
    轴孔固定画在圆心，不随取景框移动（它属于唱片本身）。
    4 倍超采样画圆再 LANCZOS 缩回，圆形边缘平滑；圆外填黑。
    ss：超采样倍数，拖动预览时可传 2 加速、松手后恢复默认 4。
    """
    if image is None:
        return None
    src = image.convert("RGBA")
    w, h = src.size
    if w <= 0 or h <= 0:
        return None

    work = size * (GUIDE_SS if ss is None else max(1, int(ss)))
    base = float(min(w, h))
    z = max(1.0, min(4.0, float(zoom)))
    side = max(1.0, min(base, base / z))       # 取景框边长（原图像素）
    rw, rh = w - side, h - side                # 框可移动余量
    left = max(0.0, min(rw, rw / 2.0 * (1.0 + max(-1.0, min(1.0, ox)))))
    top = max(0.0, min(rh, rh / 2.0 * (1.0 + max(-1.0, min(1.0, oy)))))
    x0, y0 = int(left), int(top)
    x1 = min(w, max(x0 + 1, int(round(left + side))))
    y1 = min(h, max(y0 + 1, int(round(top + side))))
    src = src.crop((x0, y0, x1, y1)).resize((work, work), Image.LANCZOS)

    # 圆形遮罩：超采样分辨率画正圆，整张图缩回目标尺寸时自然抗锯齿
    mask_hi = Image.new("L", (work, work), 0)
    ImageDraw.Draw(mask_hi).ellipse((0, 0, work - 1, work - 1), fill=255)

    # 背景色只用于「静态定格」；动画帧走 fill_bg=False，圆外留透明，
    # 由 build_guide_frames 每帧在静止画布上合成，避免背景跟着一起转。
    base_color = (0, 0, 0, 0) if not fill_bg else (bg or (0, 0, 0, 255))
    disc_hi = Image.new("RGBA", (work, work), base_color)
    disc_hi.paste(src, (0, 0), mask_hi)

    if hole:
        # 中心轴孔：小黑圆 + 细灰描边，半径按直径比例，160px 成品里也看得清
        c = work / 2.0
        r = work * 0.055
        d = ImageDraw.Draw(disc_hi)
        d.ellipse((c - r, c - r, c + r, c + r),
                  fill=(0, 0, 0, 255), outline=(205, 205, 205, 255),
                  width=max(1, int(round(work * 0.004))))

    return disc_hi.resize((size, size), Image.LANCZOS)




def build_guide_frames(disc, seconds=5.0, size=None, template="spin",
                       frame_cap=None, bg=None):
    """动画层：把做好的圆形唱片匀速顺时针转一圈，返回帧列表和每帧时长。

    disc 是 make_guide_disc(fill_bg=False) 的输出（圆外透明的高清圆片）。
    每帧新建一张静止的 bg 画布，再把旋转后的圆片贴上去——背景固定不动，
    只有唱片在转（用户要求：背景只是填充，不跟着转）。
    bg：None=黑底；透明底传 (0,0,0,0)。
    预览传 frame_cap=60 压低帧数，导出不传则用满帧。
    """
    if disc is None:
        return [], []
    out_size = int(size) if size else disc.width
    sec = max(0.5, float(seconds))
    # 预览 60 帧封顶；导出保持 40ms 满帧（最多 180 帧）不牺牲质量。
    cap = max(24, int(frame_cap)) if frame_cap else 180
    count = max(24, min(cap, int(round(sec / 0.04))))
    delay = max(20, int(round(sec * 1000 / count)))
    bg_rgba = bg or (0, 0, 0, 255)
    frames = []
    for i in range(count):
        # PIL 正角是逆时针，取负角才是样图的顺时针
        angle = -360.0 * i / count
        rot = disc.rotate(angle, resample=Image.BICUBIC, expand=False)
        if rot.width != out_size:
            rot = rot.resize((out_size, out_size), Image.LANCZOS)
        # 静止背景画布 + 贴旋转圆片：背景不随唱片转动
        canvas = Image.new("RGBA", (out_size, out_size), bg_rgba)
        canvas.alpha_composite(rot)
        frames.append(canvas)
    return frames, [delay] * count




# ---- 第二个模板：CD播放（左侧封面静止 + 右侧整圆唱片露出弓形旋转） ----
# 几何严格按用户示例图（160 基准，已渲染确认）：
#   封面 x=0..109 宽 110、占满全高 160；
#   唱片是整张完整大圆：圆心 (80,80) 正好画布正中、半径 79，CD 图铺满整圆、中间不挖空；
#   唱片被封面盖住左半，只在右侧露出约 50px 弓形；外圈保留一圈细阴影描边。
CD_COVER_RIGHT = 110.0       # 封面右缘（宽度）


CD_DISC_CX = 80.0            # 唱片圆心 x（画布正中）


CD_DISC_CY = 80.0            # 唱片圆心 y（垂直居中）


CD_DISC_R = 79.0             # 唱片半径（几乎占满画布高度）


CD_DISC_DIAM = 158.0         # 唱片直径（= 2R）




def cd_view_box(image, out_w, out_h, ox=0.0, oy=0.0, zoom=1.0):
    """按取景参数算原图裁切框，cover 填满目标比例、不露黑、不拉伸。

    返回 (box, bw, bh, rw, rh)：
      box  = 原图上的 (left, top, right, bottom) 整数裁切框；
      bw/bh = 取景框在原图里的宽高；rw/rh = 可平移余量。
    zoom=1 时框最大（cover 满目标），越大框越小、画面越放大；
    ox/oy∈[-1,1] 平移取景框，±1 顶到原图边界。
    """
    iw, ih = image.size
    iw, ih = max(1, int(iw)), max(1, int(ih))
    ow, oh = max(1, int(out_w)), max(1, int(out_h))
    ar = ow / float(oh)
    # zoom=1 的基准框：原图内满足目标比例的最大矩形（cover）
    if iw / float(ih) > ar:
        bh, bw = float(ih), float(ih) * ar
    else:
        bw, bh = float(iw), float(iw) / ar
    z = max(1.0, min(4.0, float(zoom)))
    bw, bh = bw / z, bh / z
    rw, rh = max(0.0, iw - bw), max(0.0, ih - bh)
    cx = iw / 2.0 + max(-1.0, min(1.0, ox)) * rw / 2.0
    cy = ih / 2.0 + max(-1.0, min(1.0, oy)) * rh / 2.0
    left = max(0.0, min(rw, cx - bw / 2.0))
    top = max(0.0, min(rh, cy - bh / 2.0))
    x0, y0 = int(left), int(top)
    x1 = min(iw, max(x0 + 1, int(round(left + bw))))
    y1 = min(ih, max(y0 + 1, int(round(top + bh))))
    return (x0, y0, x1, y1), bw, bh, rw, rh




def cd_cover_fill(image, w, h, ox=0.0, oy=0.0, zoom=1.0, ss=None):
    """把 image 按取景参数 cover 填满 w×h（等比、不拉伸），返回 RGBA。"""
    im = image.convert("RGBA")
    w, h = max(1, int(w)), max(1, int(h))
    box, *_ = cd_view_box(im, w, h, ox, oy, zoom)
    work = GUIDE_SS if ss is None else max(1, int(ss))
    hi = im.crop(box).resize((w * work, h * work), Image.LANCZOS)
    return hi.resize((w, h), Image.LANCZOS)




def cd_circle_mask(diameter):
    m = Image.new("L", (diameter, diameter), 0)
    ImageDraw.Draw(m).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)
    return m




def _cd_play_prerender(album, cd_image, out, cover_view, disc_view, ss,
                       transparent=False):
    """CD播放的静态层：唱片整圆 + 静止封面，只做一次，动画帧复用它。
    transparent=True 时跳过外圈灰色 glow 描边——透明底上那圈灰量化后会变近白细边。"""
    k = out / 160.0
    work = GUIDE_SS if ss is None else max(1, int(ss))
    cv = cover_view or (0.0, 0.0, 1.0)
    dv = disc_view or (0.0, 0.0, 1.0)

    r = max(1, int(round(CD_DISC_R * k)))
    tile = r * 2

    # ---- 预渲染整圆唱片（CD 图铺满圆、中心不挖空）—— 只做一次 ----
    src_cd = cd_image if cd_image is not None else album
    disc_hi = cd_cover_fill(src_cd, tile * work, tile * work,
                            dv[0], dv[1], dv[2], ss=1)
    mask_hi = cd_circle_mask(tile * work)
    disc = Image.new("RGBA", (tile * work, tile * work), (0, 0, 0, 0))
    disc.paste(disc_hi, (0, 0), mask_hi)
    # 外圈细阴影描边：单独画一层再模糊，垫在唱片下面，不跟着旋转。
    # 透明底时跳过：那圈灰在透明背景上量化后会变成断续的近白细边，很难看；
    # 黑底时才需要它做阴影衬托。
    if not transparent:
        glow = Image.new("RGBA", disc.size, (0, 0, 0, 0))
        pad = max(1, int(2 * k * work))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((pad, pad, disc.width - 1 - pad, disc.height - 1 - pad),
                   outline=(150, 150, 155, 160),
                   width=max(1, int(1.3 * k * work)))
        glow = glow.filter(ImageFilter.GaussianBlur(0.9 * work))
        disc = Image.alpha_composite(glow, disc)
    else:
        # 透明底：源图浅色边缘被 cover 铺到圆盘最外圈，会形成悬空白边。
        # 中心裁掉最外 ~2px（按工作分辨率）再放大回去，把浅色边切掉。
        trim = max(1, int(round(2.5 * k * work)))
        if disc.width > trim * 2 + 1:
            disc = disc.crop((trim, trim, disc.width - trim, disc.height - trim)) \
                       .resize((disc.width, disc.height), Image.LANCZOS)
    disc = disc.resize((tile, tile), Image.LANCZOS)

    # ---- 预渲染静止封面（上层盖住唱片左半）—— 只做一次 ----
    cover_right = max(1, int(round(CD_COVER_RIGHT * k)))
    cover = cd_cover_fill(album, cover_right, out,
                          cv[0], cv[1], cv[2], ss=work)
    cx, cy = int(round(CD_DISC_CX * k)), int(round(CD_DISC_CY * k))
    return {
        "out": out, "r": r, "disc": disc, "cover": cover,
        "cover_right": cover_right, "cx": cx, "cy": cy,
        "border": max(1, int(1.4 * k)),
    }




def _cd_play_compose(pre, angle, bg=None):
    """用预渲染层合成一帧：只 rotate 唱片，不再重新裁图/画圆。
    bg：画布背景 RGBA，None=黑底；透明底传 (0,0,0,0)。保留 alpha。
    """
    out = pre["out"]
    rot = pre["disc"].rotate(angle, resample=Image.BICUBIC, expand=False)
    canvas = Image.new("RGBA", (out, out), bg or (0, 0, 0, 255))
    canvas.paste(rot, (pre["cx"] - pre["r"], pre["cy"] - pre["r"]), rot)
    canvas.paste(pre["cover"], (0, 0))
    ImageDraw.Draw(canvas).rectangle(
        (0, 0, pre["cover_right"] - 1, out - 1),
        outline=(0, 0, 0, 255), width=pre["border"])
    return canvas




def render_cd_play_still(album, cd_image, size=None,
                         cover_view=None, disc_view=None, ss=2, bg=None,
                         transparent=False):
    """拖动/缩放时的低成本定格：只渲染 1 帧，绝不生成整段动画。"""
    if album is None:
        return None
    out = int(size) if size else GUIDE_PREVIEW_SIZE
    pre = _cd_play_prerender(album, cd_image, out, cover_view, disc_view, ss,
                             transparent=transparent)
    return _cd_play_compose(pre, 0.0, bg)




def make_cd_play_frames(album, cd_image, seconds=5.0, size=None,
                        cover_view=None, disc_view=None, ss=None,
                        frame_cap=None, bg=None, transparent=False):
    """CD播放模板动画层：封面静止，右侧整圆唱片（CD图铺满、不挖空）旋转。

    frame_cap：预览传 60 帧封顶保证交互流畅；导出不传保持 40ms 满帧。
    transparent=True 时跳过唱片外圈灰描边，避免透明底出现近白细边。
    """
    if album is None:
        return [], []
    out = int(size) if size else GUIDE_PREVIEW_SIZE
    pre = _cd_play_prerender(album, cd_image, out, cover_view, disc_view, ss,
                             transparent=transparent)

    sec = max(0.5, float(seconds))
    cap = max(24, int(frame_cap)) if frame_cap else 180
    count = max(24, min(cap, int(round(sec / 0.04))))
    delay = max(20, int(round(sec * 1000 / count)))
    frames = [_cd_play_compose(pre, -360.0 * i / count, bg) for i in range(count)]
    return frames, [delay] * count




def save_guide_gif(frames, delays, path, transparent=False, *, steam_suffix=True):
    """保存为 160×160 无限循环的 GIF；disposal=2 防止旋转帧残影。

    transparent=True 时写出真透明底：统一调色板 + 透明索引 255，
    启用 steam_suffix 时附加 Steam 透明标记。不透明时按 RGB 保存。
    """
    if not frames:
        raise ValueError("没有可导出的帧")
    if not transparent:
        rgb = [f.convert("RGB") for f in frames]
        rgb[0].save(
            path, save_all=True, append_images=rgb[1:],
            duration=delays, loop=0, disposal=2, optimize=False)
        return
    # Reserve index 255 so transparency cannot erase an opaque palette color.
    alpha_threshold = 128
    pal_img = frames[0].convert("RGB").quantize(colors=255, method=Image.MEDIANCUT)
    palette = bytes(pal_img.getpalette())
    palette = (palette + bytes(765))[:765] + palette[:3]
    pal_img.putpalette(palette)
    preserve_opaque = list(range(255)) + [0]
    pal_frames = []
    for fr in frames:
        rgba = fr.convert("RGBA")
        q = rgba.convert("RGB").quantize(palette=pal_img, dither=Image.NONE)
        q = q.point(preserve_opaque)
        a = rgba.getchannel("A")
        q.paste(255, (0, 0, q.width, q.height),
                a.point(lambda v: 255 if v < alpha_threshold else 0))
        pal_frames.append(q)
    pal_frames[0].save(
        path, save_all=True, append_images=pal_frames[1:],
        duration=delays, loop=0, disposal=2, transparency=255, optimize=False)
    if steam_suffix:
        quint_apply_steam_suffix(path)
