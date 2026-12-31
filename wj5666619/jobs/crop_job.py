"""背景裁切任务线程。

不负责：不含裁切算法。
调用方：ui.pages.crop_page"""

import os
import tempfile

from PIL import Image
from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.common.format import human_size
from wj5666619.common.net import describe
from wj5666619.media.ffmpeg.args import build_video_args
from wj5666619.media.ffmpeg.run import parse_progress
from wj5666619.media.ffmpeg.run import run_ffmpeg
from wj5666619.media.image.crop import crop_one
from wj5666619.media.image.sticker import compose_stickers



# ---------------------------------------------------------------- 后台任务 ----
def slice_filename(name, fmt, suffix=""):
    """切片输出名：保留原名主体，按导出格式定扩展名，再拼批量序号后缀。"""
    return name[:-4] + suffix + "." + fmt.lower()




class CropWorker(QThread):
    """背景切割：静态同步裁剪，动态逐段转码并上报总进度。"""
    log_sig = Signal(str)
    progress_sig = Signal(int, str)      # 百分比, 状态文字
    done_sig = Signal(list, str)

    def __init__(self, src_path, video, fmt, outdir, specs, duration,
                 stickers=None, base_w=0, zip_only=False, name_suffix=""):
        super().__init__()
        self.src_path = src_path
        self.video = video
        self.fmt = fmt
        self.outdir = outdir
        self.zip_only = zip_only
        # 不覆盖已有切片：整套切片共用同一个序号后缀（如 "_1"）；
        # 勾了 ZIP 时切片只进临时目录，ZIP 内部必须保持官方原名，故后缀为空。
        self.name_suffix = "" if zip_only else name_suffix
        # 勾了「打包成 ZIP」时，切片先写到系统临时目录；主流程打包后整目录删掉，
        # 输出目录里只留下 ZIP，不会同时散落一堆切片文件。
        self.stage_dir = tempfile.mkdtemp(prefix="steamcrop_slices_") if zip_only else None
        self.work_dir = self.stage_dir or outdir
        self.specs = specs
        self.duration = duration
        self.stickers = stickers or []       # 自定义贴图图层
        self.base_w = base_w                 # 贴图逻辑坐标基于的背景宽度
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        results = []
        try:
            total = len(self.specs)
            for idx, (_key, name, x, y, w, h) in enumerate(self.specs):
                if self._cancelled:
                    break
                out_name = slice_filename(name, self.fmt, self.name_suffix)
                if self.video:
                    path = os.path.join(self.work_dir, out_name)
                    args = build_video_args(self.src_path, x, y, w, h,
                                            self.fmt.lower(), path,
                                            self.stickers, self.base_w)
                    self.log_sig.emit(f"  转码 {out_name} ...")

                    def on_progress(line, i=idx):
                        us, _ = parse_progress(line)
                        if us is None or self.duration <= 0:
                            return
                        seg = min(100, int(us / 1_000_000 / self.duration * 100))
                        pct = min(100, (i * 100 + seg) // total)
                        self.progress_sig.emit(pct, f"第 {i + 1}/{total} 段 · {seg}%")

                    rc, err = run_ffmpeg(args, lambda: self._cancelled, on_progress)
                    if self._cancelled:
                        raise RuntimeError("已取消")
                    if rc != 0:
                        raise RuntimeError(f"{out_name} 转码失败：{err}")
                    self.log_sig.emit(f"  {out_name:24s} 完成 ({human_size(os.path.getsize(path))})")
                else:
                    src = Image.open(self.src_path).convert("RGBA")
                    if self.stickers:
                        src = compose_stickers(src, self.stickers, 0)
                    out = crop_one(src, x, y, w, h)
                    path = os.path.join(self.work_dir, out_name)
                    if self.fmt == "JPG":
                        out.convert("RGB").save(path, quality=92)
                    else:
                        out.save(path)
                    self.log_sig.emit(f"  {os.path.basename(path):24s} 输出 {out.width}×{out.height}")
                    self.progress_sig.emit((idx + 1) * 100 // total, f"第 {idx + 1}/{total} 块")
                results.append(path)
            self.done_sig.emit(results, "")
        except Exception as e:
            self.done_sig.emit(results, describe(e))
