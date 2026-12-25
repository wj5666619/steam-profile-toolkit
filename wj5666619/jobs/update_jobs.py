"""更新检查与下载线程。

不负责：不执行替换。
调用方：app.shell"""

import json
import os
import time

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.common.net import describe
from wj5666619.common.paths import app_root_dir
from wj5666619.common.paths import update_download_dir
from wj5666619.updater.download import file_md5
from wj5666619.updater.download import file_sha256
from wj5666619.version import APP_VERSION



class UpdateCheckWorker(QThread):
    """后台拉取版本清单 version.json，绝不阻塞 UI。

    成功发 ok(dict)，失败发 fail(str)。所有异常都吞掉转成信号，
    网络不通 / 地址没配好 / JSON 坏掉都不会让程序崩。
    """
    ok = Signal(dict)
    fail = Signal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            import urllib.request
            # 加随机参数绕开 CDN 缓存（nginx 静态站会忽略它），
            # 确保发版后立刻拿到新版本号而不是缓存里那份
            sep = "&" if "?" in self.url else "?"
            req = urllib.request.Request(
                f"{self.url}{sep}_t={int(time.time() * 1000)}",
                headers={"User-Agent": "wj5666619/" + APP_VERSION})
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read(256 * 1024)
            data = json.loads(raw.decode("utf-8", "replace"))
            if not isinstance(data, dict):
                raise ValueError("版本号文件内容不是 JSON 对象")
            if not str(data.get("version", "")).strip():
                raise ValueError("版本号文件缺少 version 字段")
            self.ok.emit(data)
        except Exception as e:
            self.fail.emit(describe(e))




class UpdateDownloadWorker(QThread):
    """后台下载新版 exe（外置版还会带 ffmpeg）到 data/update/。

    进度发 progress(int, str)，成功发 ok(dict)，失败发 fail(str)。
    .part 临时文件写完改名；可选 md5 校验防止下到损坏/被篡改的包。
    ffmpeg 处理：给了 ffmpeg_url 时，先查本地 data/bin/ffmpeg.exe —— 存在且
    md5 匹配就跳过（省 100MB 流量），否则下载并校验，路径放进 ok 的 extra_copies。
    可取消；取消或失败都清理 .part，绝不留下半个文件。
    """
    progress = Signal(int, str)   # 百分比, 状态文字
    ok = Signal(dict)             # {"path": 新exe路径, "md5": 实际md5, "sha256": 实际sha256, "extra_copies": [...]}
    fail = Signal(str)

    def __init__(self, url, expected_md5="", timeout=900,
                 ffmpeg_url="", ffmpeg_md5="", expected_sha256=""):
        super().__init__()
        self.url = str(url or "").strip()
        self.expected_md5 = str(expected_md5 or "").strip().lower()
        self.expected_sha256 = str(expected_sha256 or "").strip().lower()
        self.timeout = timeout
        self.ffmpeg_url = str(ffmpeg_url or "").strip()
        self.ffmpeg_md5 = str(ffmpeg_md5 or "").strip().lower()
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def _download_one(self, url, dest, expect_md5, pct_lo, pct_hi, label,
                      expect_sha256=""):
        """下载单个文件到 dest（.part 中转 + 校验），返回 (实际md5, 实际sha256)。

        清单里同时给 sha256 和 md5 时以 sha256 为准（MD5 已可人为构造碰撞）。
        """
        import urllib.request
        tmp = dest + ".part"
        req = urllib.request.Request(url, headers={"User-Agent": "wj5666619/" + APP_VERSION})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp, \
                open(tmp, "wb") as f:
            length = int(resp.headers.get("Content-Length") or 0)
            got = 0
            last_pct = -1
            while True:
                if self._cancel:
                    raise RuntimeError("已取消下载")
                chunk = resp.read(128 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                got += len(chunk)
                if length:
                    pct = pct_lo + min(pct_hi - pct_lo - 1,
                                       int((got - 1024) * (pct_hi - pct_lo) / max(1, length - 1024)))
                    pct = max(pct_lo, pct)
                    if pct != last_pct:
                        mb = got / 1024 / 1024
                        total_mb = length / 1024 / 1024
                        self.progress.emit(pct, f"{label} {mb:.1f}/{total_mb:.1f} MB")
                        last_pct = pct
                else:
                    if got % (2 * 1024 * 1024) < 128 * 1024:
                        self.progress.emit(pct_lo, f"{label} {got / 1024 / 1024:.1f} MB")
        if got < 1024:
            raise RuntimeError("下载到的文件太小，可能被服务器拦截：" + label)
        # 大包算 sha256 要几秒，先把进度顶到本段上限，别让用户以为卡死
        self.progress.emit(max(pct_lo, pct_hi - 1), f"{label} 校验完整性...")
        md5_actual = sha_actual = ""
        if expect_sha256:
            sha_actual = file_sha256(tmp)
            if sha_actual != expect_sha256:
                os.remove(tmp)
                raise RuntimeError(
                    f"{label}校验失败：SHA-256 期望 {expect_sha256[:12]}，"
                    f"实际 {sha_actual[:12]}。\n"
                    "文件可能被替换或下载不完整，已中止。请改天再试，"
                    "若反复出现请把这条信息发给作者。")
        elif expect_md5:
            md5_actual = file_md5(tmp)
            if md5_actual != expect_md5:
                os.remove(tmp)
                raise RuntimeError(
                    f"{label}校验失败：期望 {expect_md5[:12]}，实际 {md5_actual[:12]}。\n"
                    "可能下载不完整或地址指向了错误文件，请稍后重试。")
        os.replace(tmp, dest)
        return md5_actual, sha_actual

    def run(self):
        tmp = None
        extra = []
        try:
            if not self.url.startswith(("http://", "https://")):
                raise RuntimeError("下载地址不是有效的 http/https 链接")
            outdir = update_download_dir()
            os.makedirs(outdir, exist_ok=True)
            final = os.path.join(outdir, "wj5666619_new.exe")
            tmp = final + ".part"
            # 上次已经下完、但替换/安装没走完（关得早、安装包被占用等）：
            # 校验一致就直接复用，别让用户再等 100 MB。校验不过当没有。
            if (self.expected_sha256 and os.path.isfile(final)
                    and file_sha256(final) == self.expected_sha256):
                self.progress.emit(100, "已有完整安装包，准备安装...")
                self.ok.emit({"path": final, "md5": "",
                              "sha256": self.expected_sha256,
                              "extra_copies": []})
                return
            # 有 ffmpeg 任务时，exe 占进度 0~60%，ffmpeg 占 60~100%
            exe_hi = 60 if self.ffmpeg_url.startswith(("http://", "https://")) else 100
            self.progress.emit(0, "下载新版程序...")
            md5_actual, sha_actual = self._download_one(
                self.url, final, self.expected_md5, 0, exe_hi,
                "下载新版程序", self.expected_sha256)
            tmp = None  # _download_one 自己负责 .part 落盘与清理

            # 外置 ffmpeg：本地已有且 md5 匹配就跳过；否则下载到 update 目录待更新器部署
            if self.ffmpeg_url.startswith(("http://", "https://")):
                local_ffmpeg = os.path.join(app_root_dir(), "data", "bin", "ffmpeg.exe")
                need = True
                if os.path.isfile(local_ffmpeg) and self.ffmpeg_md5:
                    if file_md5(local_ffmpeg) == self.ffmpeg_md5:
                        need = False
                if need:
                    self.progress.emit(exe_hi, "下载 ffmpeg 组件...")
                    ffmpeg_new = os.path.join(outdir, "ffmpeg_new.exe")
                    self._download_one(self.ffmpeg_url, ffmpeg_new, self.ffmpeg_md5,
                                       exe_hi, 100, "下载 ffmpeg")
                    extra.append((ffmpeg_new, local_ffmpeg))
            self.progress.emit(100, "下载完成，准备替换...")
            self.ok.emit({"path": final, "md5": md5_actual,
                          "sha256": sha_actual, "extra_copies": extra})
        except Exception as e:
            if tmp:
                try:
                    os.remove(tmp)
                except Exception:
                    pass
            self.fail.emit(describe(e))
