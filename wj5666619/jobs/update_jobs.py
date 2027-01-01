"""更新检查与下载线程。

不负责：不执行替换。
调用方：app.shell"""

import json
import os
import time

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.common.net import describe, proxies
from wj5666619.common.paths import app_root_dir
from wj5666619.common.paths import update_download_dir
from wj5666619.updater.download import file_md5
from wj5666619.updater.download import file_sha256
from wj5666619.version import APP_VERSION



class UpdateCheckWorker(QThread):
    """后台拉取版本清单 version.json，绝不阻塞 UI。

    成功发 ok(dict)，失败发 fail(str)。所有异常都吞掉转成信号，
    网络不通 / 地址没配好 / JSON 坏掉都不会让程序崩。
    检查地址按候选列表逐源回退：直连不通再走国内加速镜像。
    """
    ok = Signal(dict)
    fail = Signal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        import urllib.request
        from wj5666619.updater.manifest import check_candidate_urls
        from wj5666619.common.net import proxies
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler(proxies()))
        last_err = ""
        for u in check_candidate_urls(self.url):
            try:
                # 加随机参数绕开 CDN 缓存（nginx 静态站会忽略它），
                # 确保发版后立刻拿到新版本号而不是缓存里那份
                sep = "&" if "?" in u else "?"
                req = urllib.request.Request(
                    f"{u}{sep}_t={int(time.time() * 1000)}",
                    headers={"User-Agent": "SteamCanvas/" + APP_VERSION})
                with opener.open(req, timeout=8) as resp:
                    raw = resp.read(256 * 1024)
                data = json.loads(raw.decode("utf-8", "replace"))
                if not isinstance(data, dict):
                    raise ValueError("版本号文件内容不是 JSON 对象")
                if not str(data.get("version", "")).strip():
                    raise ValueError("版本号文件缺少 version 字段")
                self.ok.emit(data)
                return
            except Exception as e:
                last_err = describe(e)
        self.fail.emit(last_err or "所有更新源均不可用")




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
                 ffmpeg_url="", ffmpeg_md5="", expected_sha256="",
                 fallback_url=""):
        super().__init__()
        self.url = str(url or "").strip()
        self.fallback_url = str(fallback_url or "").strip()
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
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler(proxies()))
        tmp = dest + ".part"
        req = urllib.request.Request(url, headers={"User-Agent": "SteamCanvas/" + APP_VERSION})
        with opener.open(req, timeout=self.timeout) as resp, \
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

    def _download_with_fallback(self, urls, dest, expect_md5, pct_lo, pct_hi,
                                 label, expect_sha256=""):
        """按源逐个下载：主源候选（直连+镜像）不通/损坏，再换下一个源的候选。

        任一源下载并校验通过即返回；全部失败才抛最后一个异常。
        每次尝试前清掉上一源可能残留的半成品 .part。
        """
        from wj5666619.updater.manifest import candidate_urls
        source_urls = urls if isinstance(urls, list) else [urls]
        candidates = []
        seen = set()
        for source in source_urls:
            for c in candidate_urls(source):
                if c not in seen:
                    seen.add(c)
                    candidates.append(c)
        if not candidates:
            raise RuntimeError("下载地址不是有效的 http/https 链接")
        last_err = None
        total = len(candidates)
        for i, u in enumerate(candidates):
            if self._cancel:
                raise RuntimeError("已取消下载")
            for suffix in (".part", ""):
                stale = dest + suffix
                try:
                    if os.path.exists(stale):
                        os.remove(stale)
                except Exception:
                    pass
            try:
                self.progress.emit(pct_lo, f"{label}（源 {i + 1}/{total}）...")
                return self._download_one(
                    u, dest, expect_md5, pct_lo, pct_hi, label, expect_sha256)
            except Exception as e:
                last_err = e
        raise last_err or RuntimeError(f"{label}：所有下载源均不可用")

    def run(self):
        tmp = None
        extra = []
        try:
            outdir = update_download_dir()
            os.makedirs(outdir, exist_ok=True)
            final = os.path.join(outdir, "SteamCanvas_new.exe")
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
            md5_actual, sha_actual = self._download_with_fallback(
                [self.url, self.fallback_url], final, self.expected_md5, 0, exe_hi,
                "下载新版程序", self.expected_sha256)
            tmp = None  # 下载成功后 .part 已被 _download_one 改名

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
                    self._download_with_fallback(
                        self.ffmpeg_url, ffmpeg_new, self.ffmpeg_md5,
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
