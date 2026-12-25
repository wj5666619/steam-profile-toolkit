"""黄金基线回归：拿当前实现的结果和一份冻结的期望值逐项比对。

来历：拆包时这个脚本做的是「旧单文件 vs 新包」对拍（85 项）。`_legacy.py` 退休后，
把当年旧实现的结果录成 `tests/golden/baseline.json` 存下来，对拍对象由「旧实现」
换成「冻结金值」——检查的内容一字没少，还不用再养着 8000 行死代码。

比对四类结果：算术返回值、格式化文字、ffmpeg 参数字符串、图像像素 sha256。

用法：
    python scripts/compare.py              # 校验，不一致时退出码 1
    python scripts/compare.py --record     # 以当前实现重录基线（确认行为变更符合预期后才用）

注意：`--record` 是「把现状当正确答案」，只在**有意改变行为**时用，别拿它掩盖回归。
"""

import hashlib
import json
import os
import sys
import tempfile
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

GOLDEN = os.path.join(ROOT, "tests", "golden", "baseline.json")

from PIL import Image, ImageDraw  # noqa: E402


# ---------------------------------------------------------------- 工具 ------
def safe(fn, *a, **k):
    """异常也当结果：只比类型名，不比 message（message 会随环境变化）。"""
    try:
        return ("ok", fn(*a, **k))
    except Exception as e:
        return ("err", type(e).__name__)


def img_hash(img):
    if img is None:
        return None
    return hashlib.sha256(img.convert("RGB").tobytes()).hexdigest()


def sample_image(w=800, h=600):
    """固定图案，保证每次生成的像素完全一致。"""
    img = Image.new("RGB", (w, h), (30, 40, 60))
    d = ImageDraw.Draw(img)
    for i in range(0, w, 40):
        d.rectangle([i, 0, i + 20, h], fill=(200, 80 + i % 120, 40))
    d.ellipse([w // 4, h // 4, w // 2, h // 2], fill=(250, 240, 120))
    return img


def canon(v):
    """统一成可比较、可落盘的规范形式（tuple/list、None 都归一）。"""
    return json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)


def resolve():
    """把当前实现按用途分组，用例只认 M.geo / M.fmt 这样的逻辑名。"""
    import wj5666619.common.format as n_format
    import wj5666619.media.geometry as n_geo
    import wj5666619.media.ffmpeg.args as n_args
    import wj5666619.media.ffmpeg.quint_args as n_qargs
    import wj5666619.media.image.quint as n_quint
    import wj5666619.media.image.crop as n_crop
    import wj5666619.media.image.sticker as n_sticker
    import wj5666619.media.image.guide as n_guide
    import wj5666619.updater.script as n_script
    import wj5666619.version as n_version
    return SimpleNamespace(geo=n_geo, fmt=n_format, args=n_args, qargs=n_qargs,
                           quint=n_quint, crop=n_crop, sticker=n_sticker,
                           guide=n_guide, script=n_script, version=n_version)


# ---------------------------------------------------------------- 用例 ------
def build_cases():
    """(名字, fn(M)) —— fn 只依赖 M 上的逻辑模块名，所以同一份用例能跑任意实现。"""
    cases = []

    def add(name, fn):
        cases.append((name, fn))

    # ---- 纯算术：取景归一 / 分段 / 尺寸 / 裁切框 ----
    views = [None, (0, 0, 1.0, 0.0), (0.3, -0.2, 1.5, 0), (0, 0, 0.5, 15),
             (-1, -1, 4.0, -30), ("bad",), (0.1, 0.2, -3, 720)]
    for v in views:
        add(f"quint_normalize_view{v}", lambda M, v=v: M.geo.quint_normalize_view(v))

    for sc in (1.0, 0.5, 1.3, 0.2):
        add(f"quint_segments({sc})", lambda M, sc=sc: M.geo.quint_segments(sc))

    sizes = [(1920, 1080), (449, 449), (1001, 449), (840, 360), (100, 100)]
    for w, h in sizes:
        add(f"is_repeating({w},{h})", lambda M, w=w, h=h: M.geo.is_repeating(w, h))
        add(f"source_size({w},{h})",
            lambda M, w=w, h=h: M.geo.source_size(w, h, M.geo.is_repeating(w, h)))
        add(f"calc_specs({w},{h})", lambda M, w=w, h=h: M.geo.calc_specs(w, h))
        for x, y, cw, ch in [(0, 0, 100, 100), (10, 20, w // 2, h // 3), (-5, 0, 50, 50)]:
            add(f"crop_box({w},{h},{x},{y},{cw},{ch})",
                lambda M, w=w, h=h, x=x, y=y, cw=cw, ch=ch:
                M.geo.crop_box(w, h, x, y, cw, ch))

    # ---- 格式化 ----
    for n in (0, 1, 1023, 1024, 12345, 5 * 1024 * 1024, 999999999):
        add(f"human_size({n})", lambda M, n=n: M.fmt.human_size(n))
    for t in (0, 1.5, 59.9, 61, 3725.4):
        add(f"fmt_time({t})", lambda M, t=t: M.fmt.fmt_time(t))
    for c in ("#ff8800", "ff8800", "#000000", "bad", ""):
        add(f"hex_rgb({c})", lambda M, c=c: safe(M.fmt.hex_rgb, c))

    # ---- 版本 ----
    # 两边都显式传 local，避免各自读模块级 APP_VERSION（那个值会随发版变）。
    for a, b in [("1.2.3", "1.2.2"), ("1.0", "1.0"), ("2.0.1", "1.9.9"), ("1.0.0", "0.9")]:
        add(f"version_newer({a},{b})", lambda M, a=a, b=b: M.version.version_newer(a, b))
    for s in ("v1.2.3", "1.2", "1.2.3.4", ""):
        add(f"parse_version({s})", lambda M, s=s: M.version.parse_version(s))

    # ---- ffmpeg 参数（比字符串，不比视频字节）----
    add("build_gif_args", lambda M: M.args.build_gif_args("in.mp4", "out.gif", 15, 256))
    add("build_gif_args(fps0)", lambda M: M.args.build_gif_args("in.mp4", "out.gif", 0, 128))
    for fmt in ("gif", "mp4"):
        add(f"build_video_args({fmt})",
            lambda M, fmt=fmt: M.args.build_video_args(
                "in.mp4", 10, 20, 300, 200, fmt, "out." + fmt))

    for view in (None, (0.2, 0, 1.2, 0), (0, 0, 0.7, 10)):
        add(f"quint_filter_graph{view}",
            lambda M, view=view: M.qargs.quint_filter_graph(
                15, 1.0, 256, "bayer", 0, M.geo.quint_segments(), view=view,
                src_size=(1920, 1080)))
    add("quint_build_args",
        lambda M: M.qargs.quint_build_args(
            "in.mp4", 15, 1.0, 256, "bayer", 0, M.geo.quint_segments(),
            [f"o{i}.gif" for i in range(5)],
            start=1.5, end=6.0, src_size=(1920, 1080)))

    # ---- 图像像素 ----
    src = sample_image()
    for view in (None, (0, 0, 1.0, 0), (0.4, -0.3, 1.8, 0), (0, 0, 0.6, 20)):
        add(f"quint_stage_image{view}",
            lambda M, view=view: img_hash(M.quint.quint_stage_image(src, view)))

    add("crop_one", lambda M: img_hash(M.crop.crop_one(src, 40, 30, 300, 200)))
    add("make_guide_disc", lambda M: img_hash(M.guide.make_guide_disc(src, size=240)))

    def _frames(M):
        disc = M.guide.make_guide_disc(src, size=240)
        frames, delays = M.guide.build_guide_frames(disc, seconds=1.0, size=160, frame_cap=8)
        return {"count": len(frames), "delays": list(delays),
                "pixels": [img_hash(i) for i in frames]}

    add("build_guide_frames", _frames)

    def _stickers(M):
        frame = Image.new("RGBA", (60, 40), (255, 0, 0, 180))
        layer = M.sticker.StickerLayer("sticker.png", 120, 90, 60, 40, [frame], [100])
        bg = Image.new("RGBA", (400, 300), (0, 0, 255, 255))
        return img_hash(M.sticker.compose_stickers(bg, [layer], 0))

    add("compose_stickers", _stickers)

    # ---- 更新脚本：写出来的 bat 必须逐字节一致 ----
    def _updater(M):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.py")
            M.script.write_updater_script(r"C:\Program Files\wj5666619\app.exe",
                                          r"C:\Program Files\wj5666619\app_new.exe",
                                          1234, p)
            with open(p, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()

    add("write_updater_script", _updater)
    return cases


# ---------------------------------------------------------------- 主流程 -----
def collect(M):
    """跑全部用例，返回 {名字: 规范化结果}。用例抛异常也记成结果，不中断整轮。"""
    out = {}
    for name, fn in build_cases():
        try:
            out[name] = json.loads(canon(fn(M)))
        except Exception as e:
            out[name] = ["err", type(e).__name__]
    return out


def main(argv):
    record = "--record" in argv
    cur = collect(resolve())

    if record:
        os.makedirs(os.path.dirname(GOLDEN), exist_ok=True)
        with open(GOLDEN, "w", encoding="utf-8") as f:
            json.dump(cur, f, ensure_ascii=False, indent=1, sort_keys=True)
        print(f"已重录基线：{len(cur)} 项 → {os.path.relpath(GOLDEN, ROOT)}")
        return 0

    if not os.path.isfile(GOLDEN):
        print(f"!! 缺少基线文件 {GOLDEN}，先跑一次 --record")
        return 1
    with open(GOLDEN, encoding="utf-8") as f:
        base = json.load(f)

    bad = []
    for name, exp in base.items():
        got = cur.get(name, "<缺失>")
        if canon(got) != canon(exp):
            bad.append(name)
            print(f"FAIL {name}")
            print(f"  期望={str(exp)[:200]}")
            print(f"  实际={str(got)[:200]}")
    extra = sorted(set(cur) - set(base))
    if extra:
        print(f"注意：有 {len(extra)} 项用例不在基线里（新加的？）：{extra[:5]}")

    total = len(base)
    print(f"\n{total - len(bad)}/{total} 一致")
    if bad:
        print("不一致项:", bad)
        return 1
    print("全部一致 ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
