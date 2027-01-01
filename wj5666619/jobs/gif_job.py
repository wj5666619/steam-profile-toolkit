"""GIF 压缩任务线程。

不负责：不含编码参数构造。
调用方：ui.pages.gif_page"""

import os
import shutil
import tempfile

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.media.ffmpeg.args import build_gif_args, build_extreme_gif_args, extreme_gif_filters
from wj5666619.media.ffmpeg.run import parse_progress
from wj5666619.media.ffmpeg.run import run_ffmpeg
from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image import anim_tools



class GifWorker(QThread):
    """GIF 工具：压缩 GIF 或视频转 GIF，尺寸原样，实时进度。"""
    log_sig = Signal(str)
    progress_sig = Signal(int, str)
    done_sig = Signal(str, str)

    def __init__(self, src_path, output, fps, colors, duration, extreme=False):
        super().__init__()
        self.src_path = src_path
        self.output = output
        self.fps = fps
        self.colors = colors
        self.duration = duration
        self.extreme = extreme
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def _encode(self, args, index=0, count=1):
        def on_progress(line):
            us, frame = parse_progress(line)
            if self.duration > 0 and us is not None:
                fraction = min(1, max(0, us / 1_000_000 / self.duration))
                pct = min(99, int(100 * (index + fraction) / count))
                self.progress_sig.emit(pct, f"{pct}%")
            elif frame is not None:
                self.progress_sig.emit(100 * index // count, f"已处理 {frame} 帧")

        if self._cancelled:
            raise RuntimeError("已取消")
        rc, err = run_ffmpeg(args, lambda: self._cancelled, on_progress)
        if self._cancelled:
            raise RuntimeError("已取消")
        if rc != 0:
            raise RuntimeError("转换失败：" + err)

    def _compress(self):
        is_gif = self.src_path.lower().endswith(".gif")
        filters = list(extreme_gif_filters(self.fps, preserve_alpha=is_gif))
        # 同盘临时文件保证取消或失败时不会覆盖已有成品。
        with tempfile.TemporaryDirectory(dir=os.path.dirname(self.output)) as folder:
            results = []
            for index, (name, graph) in enumerate(filters):
                path = os.path.join(folder, f"{index}.gif")
                self.log_sig.emit(f"极限压缩 {index + 1}/{len(filters)} · {name}")
                self._encode(build_extreme_gif_args(self.src_path, path, graph), index, len(filters))
                size = os.path.getsize(path)
                if not size:
                    raise RuntimeError("未生成有效帧，请提高目标帧率。")
                results.append((size, path, name))
                self.log_sig.emit(f"{name} · {size / 1048576:.2f} MB")
            size, best, name = min(results)
            if is_gif and self.fps == 0 and os.path.getsize(self.src_path) <= size:
                shutil.copyfile(self.src_path, best)
                name = "原 GIF（重新编码无法进一步缩小）"
            if self._cancelled:
                raise RuntimeError("已取消")
            os.replace(best, self.output)
            self.log_sig.emit(f"采用方案：{name}")

    def run(self):
        try:
            self.log_sig.emit("开始处理（保持原始尺寸，不缩放）...")
            if self.extreme:
                self._compress()
            else:
                self._encode(build_gif_args(self.src_path, self.output, self.fps, self.colors))
            self.progress_sig.emit(100, "100%")
            self.done_sig.emit(self.output, "")
        except Exception as e:
            self.done_sig.emit("", describe(e))


class BatchGifWorker(GifWorker):
    item = Signal(int,str)
    summary = Signal(int,int,bool)

    def __init__(self, paths, folder, fps, colors, extreme, mb):
        super().__init__("", "", fps, colors, 0, extreme)
        self.exchange = None
        self.paths = paths
        self.folder = folder
        self.limit = mb * 1024**2

    def process_file(self, path):
        from pathlib import Path
        from wj5666619.common.paths import unique_path
        from wj5666619.media.ffmpeg.probe import probe_media
        from wj5666619.media.image.batch_image import compress_picture, optimize_animation
        src = Path(path)
        if not src.is_file():
            raise FileNotFoundError(f"文件不存在：{path}")
        ext = src.suffix.lower()
        with tempfile.TemporaryDirectory(dir=self.folder) as tmp:
            result = Path(tmp)/("result"+ext)
            picture = ext in (".png",".jpg",".jpeg",".webp") and compress_picture(
                src,result,self.limit,lambda:self._cancelled)
            if not picture:
                result = Path(tmp)/"result.gif"
                if (self.limit and ext==".gif") or ext in (".webp",".png"):
                    optimize_animation(src,result,self.limit,lambda:self._cancelled,self.log_sig.emit)
                else:
                    self.src_path,self.output = path,str(result)
                    _,_,self.duration = probe_media(path)
                    if self.extreme and not self.limit:
                        self._compress()
                    else:
                        self._encode(build_gif_args(path,self.output,0 if self.limit else self.fps,
                                                    256 if self.limit else self.colors))
                    if self.limit and result.stat().st_size >= self.limit:
                        reduced = Path(tmp)/"reduced.gif"
                        optimize_animation(result,reduced,self.limit,lambda:self._cancelled,self.log_sig.emit)
                        if reduced.stat().st_size < result.stat().st_size:
                            result = reduced
            if self._cancelled:
                raise ValueError("已取消")
            size = result.stat().st_size
            if not size:
                raise ValueError("未生成有效文件")
            suffix = "_compressed" if picture or ext==".gif" else "_converted"
            out = unique_path(os.path.join(self.folder,src.stem+suffix+result.suffix))
            if self.exchange is not None and size < self.limit:
                self.returned = (result.suffix,result.read_bytes())
            os.rename(result,out)
            self.log_sig.emit(f"{src.stat().st_size/1048576:.2f} → {size/1048576:.2f} MB  ·  {out}")
            return size

    def run(self):
        results = [("",b"")]*len(self.paths)
        success = over = 0
        for index,path in enumerate(self.paths):
            if self._cancelled:
                break
            self.item.emit(index,"处理中")
            try:
                self.returned = ("",b"")
                size = self.process_file(path)
                results[index] = self.returned
                big = bool(self.limit and size >= self.limit)
                over += big
                success += 1
                self.item.emit(index,("仍超限" if big else "完成")+f" · {size/1048576:.2f} MB")
            except Exception as exc:
                self.item.emit(index,"已取消" if self._cancelled else "失败")
                self.log_sig.emit(os.path.basename(path)+" · "+describe(exc))
        if self.exchange is not None:
            self.exchange["results"] = results
            self.exchange = None
        self.summary.emit(success,over,self._cancelled)


class AnimToolWorker(QThread):
    """GIF 动画小工具：往返循环 / 变速 / 逐帧导出 / 倒放 / 镜像，单文件处理。

    模式 mode: "boomerang" / "speed" / "extract" / "reverse" / "mirror_h" / "mirror_v"。
    """
    log_sig = Signal(str)
    done_sig = Signal(str, str)   # (产物路径或目录, 错误文本)

    MODES = ("boomerang", "speed", "extract", "reverse", "mirror_h", "mirror_v", "seamless")

    def __init__(self, src, outdir, mode, factor=1.0, colors=256, overlap=0.2):
        super().__init__()
        self.src = src
        self.outdir = outdir
        self.mode = mode
        self.factor = factor
        self.colors = colors
        self.overlap = overlap
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            if self.mode not in self.MODES:
                raise ValueError("未知的动画工具模式")
            stem = os.path.splitext(os.path.basename(self.src))[0]
            os.makedirs(self.outdir, exist_ok=True)
            if self.mode == "boomerang":
                out = unique_path(os.path.join(self.outdir, f"{stem}_boomerang.gif"))
                count = anim_tools.boomerang(self.src, out,
                                             cancelled=self._cancelled, colors=self.colors)
                self.log_sig.emit(f"往返循环完成 · {count} 帧 · {out}")
            elif self.mode == "speed":
                out = unique_path(os.path.join(self.outdir, f"{stem}_speed.gif"))
                count = anim_tools.change_speed(self.src, out, self.factor,
                                                cancelled=self._cancelled, colors=self.colors)
                self.log_sig.emit(f"变速完成 · {self.factor:g} 倍速 · {count} 帧 · {out}")
            elif self.mode == "reverse":
                out = unique_path(os.path.join(self.outdir, f"{stem}_reverse.gif"))
                count = anim_tools.reverse_gif(self.src, out,
                                               cancelled=self._cancelled, colors=self.colors)
                self.log_sig.emit(f"倒放完成 · {count} 帧 · {out}")
            elif self.mode == "seamless":
                out = unique_path(os.path.join(self.outdir, f"{stem}_loop.gif"))
                count = anim_tools.seamless_loop(self.src, out, self.overlap,
                                                 cancelled=self._cancelled,
                                                 colors=self.colors)
                self.log_sig.emit(f"无缝循环完成 · {count} 帧 · {out}")
            elif self.mode in ("mirror_h", "mirror_v"):
                direction = "horizontal" if self.mode == "mirror_h" else "vertical"
                suffix = "mirror_h" if self.mode == "mirror_h" else "mirror_v"
                out = unique_path(os.path.join(self.outdir, f"{stem}_{suffix}.gif"))
                count = anim_tools.mirror_gif(self.src, out, direction,
                                              cancelled=self._cancelled, colors=self.colors)
                self.log_sig.emit(f"镜像完成 · {count} 帧 · {out}")
            else:
                folder = os.path.join(self.outdir, f"{stem}_frames")
                saved = anim_tools.extract_gif_frames(self.src, folder,
                                                      cancelled=self._cancelled)
                out = folder
                self.log_sig.emit(f"已导出 {len(saved)} 帧 · {folder}")
            self.done_sig.emit(out, "")
        except Exception as e:
            self.done_sig.emit("", describe(e))


class MergeWorker(QThread):
    """多素材顺序合并：多个 GIF / 图片串联成一条动画。"""
    log_sig = Signal(str)
    done_sig = Signal(str, str)

    def __init__(self, paths, outdir, colors=256):
        super().__init__()
        self.paths = list(paths)
        self.outdir = outdir
        self.colors = colors
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            if len(self.paths) < 2:
                raise ValueError("合并至少需要 2 个素材")
            os.makedirs(self.outdir, exist_ok=True)
            out = unique_path(os.path.join(self.outdir, "merged.gif"))
            count = anim_tools.merge_gifs(self.paths, out,
                                          cancelled=self._cancelled, colors=self.colors)
            self.log_sig.emit(f"合并完成 · {count} 帧 · {out}")
            self.done_sig.emit(out, "")
        except Exception as e:
            self.done_sig.emit("", describe(e))

