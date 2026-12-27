"""主页截图 / 录制任务：浏览器打开个人主页，出静态长图或动图 GIF。

真机行为（素材加载等待、CDP 裁剪区、帧抓取节奏）需在可见桌面 + 已登录 Steam
环境验证；本模块离线可校验链接格式、录制参数与任务编排。

不负责：上传作品；不碰 image 层。
调用方：ui.pages.upload_page
"""
import os
import re
import tempfile

from wj5666619.common.net import describe
from wj5666619.media.ffmpeg.profile_recording import Recording, gif_encode_args
from wj5666619.media.ffmpeg.run import run_ffmpeg
from wj5666619.services.workshop.uploaders import UploadWorker

# 个人主页两种形态：id/<短名> 或 profiles/<17 位 steamid>
_PROFILE_RE = re.compile(
    r"https://steamcommunity.com/(id/[A-Za-z0-9_-]{1,100}|profiles/[0-9]{17})/?$")


def public_profile(value):
    """校验个人主页链接，返回规范化 URL；非法或空返回 None。"""
    v = str(value or "").strip().rstrip("/")
    if not v:
        return None
    if re.fullmatch(r"[0-9]{17}", v):
        v = "https://steamcommunity.com/profiles/" + v
    elif v.startswith("steamcommunity.com"):
        v = "https://" + v
    elif v.startswith(("id/", "profiles/")):
        v = "https://steamcommunity.com/" + v
    elif not v.startswith(("http://", "https://")):
        return None
    m = _PROFILE_RE.match(v)
    if not m:
        return None
    return "https://steamcommunity.com/" + m.group(1)


class ProfileCaptureJob(UploadWorker):
    """打开个人主页，截图为静态长图 PNG，或按 Recording 录成 GIF。

    录制与静态共用持久 profile 登录态；全程可取消，收尾只清缓存不删登录态。
    """

    def __init__(self, browser, output, full=True, scale=1.0, url="",
                 saved_id="", recording=None):
        super().__init__([], browser, "")
        self.output = str(output or "")
        self.full = bool(full)
        self.scale = float(scale or 1.0)
        self.url = public_profile(url)
        self.saved_id = str(saved_id or "")
        self.recording = recording  # None = 静态长图；Recording = 动图

    def _target_url(self):
        return self.url or "https://steamcommunity.com/my/"

    def _capture_static(self, driver):
        """CDP 整页截图存为 output 长图 PNG。"""
        self._check()
        shot = driver.execute_cdp_cmd("Page.captureScreenshot", {
            "captureBeyondViewport": True,
            "format": "png",
        })
        import base64
        raw = base64.b64decode(shot.get("data", ""))
        if not raw:
            raise RuntimeError("主页截图为空，请刷新后重试。")
        with open(self.output, "wb") as f:
            f.write(raw)

    def _record(self, driver, recording):
        """按帧率抓帧到临时目录，再用 ffmpeg 合成 GIF 到 output。"""
        frames = int(max(1, recording.seconds * recording.fps))
        with tempfile.TemporaryDirectory() as folder:
            pattern = os.path.join(folder, "frame_%04d.png")
            for i in range(frames):
                self._check()
                shot = driver.execute_cdp_cmd("Page.captureScreenshot", {
                    "captureBeyondViewport": False, "format": "png",
                })
                import base64
                raw = base64.b64decode(shot.get("data", ""))
                if not raw:
                    raise RuntimeError("录制帧为空，请刷新后重试。")
                with open(pattern % (i + 1), "wb") as f:
                    f.write(raw)
                self.progress_sig.emit(
                    int(100 * i / max(1, frames)), f"录制帧 {i + 1}/{frames}")
            rc, err = run_ffmpeg(
                gif_encode_args(pattern, self.output, recording),
                cancel_flag=lambda: self._cancelled)
            if rc != 0:
                raise RuntimeError("主页动图合成失败：" + err[-300:])

    def run(self):
        driver = None
        try:
            self._begin_profile_lock()
            self._driver = self._new_driver(keep_prompts=True)
            driver = self._driver
            driver.get(self._target_url())
            self._wait_for(
                lambda d: d.execute_script(
                    "return !!window.g_steamID && "
                    "window.g_rgProfileData?.steamid === window.g_steamID"),
                300, "等待登录并进入自己的 Steam 主页。")
            self._remember_identity(driver)
            if self.recording is not None:
                self._record(driver, self.recording)
            else:
                self._capture_static(driver)
            self.progress_sig.emit(100, "截图完成")
            self.done_sig.emit("")
        except Exception as e:
            self.done_sig.emit(describe(e))
        finally:
            if driver is not None:
                try:
                    driver.quit()
                except Exception:
                    pass
            self._close_profile()
            self._end_profile_lock()
