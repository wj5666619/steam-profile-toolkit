"""主页快照切回：把已保存的展柜排版按快照逐槽回挂到线上主页。

复刻内置扩展 manager.js 的 ``placeOnShowcase``：
端点 ``<g_rgProfileData.url>ajaxsetshowcaseconfig``，POST 表单，逐槽提交
``customization_type / purchaseid / slot / appid / publishedfileid / sessionid``，
成功判据 ``JSON.result === 1``。

真机（登录态、槽位字段、回挂结果）需在已登录桌面浏览器验证；离线只校验
参数构造。本模块不碰 image 层、不碰控件。
调用方：ui.pages.upload_page
"""
from urllib.parse import urlencode

from wj5666619.common.net import describe
from wj5666619.services.workshop import showcase
from wj5666619.services.workshop.uploaders import UploadWorker

# 页面内同步 XHR 提交；同源 cookie 自动携带。同步返回，execute_script 即可取结果。
_POST_JS = """
var xhr = new XMLHttpRequest();
xhr.open('POST', arguments[0], false);
xhr.setRequestHeader('Content-Type', 'application/x-www-form-urlencoded');
xhr.send(arguments[1]);
return { status: xhr.status, text: xhr.responseText || '' };
"""

_IDENTITY_JS = """
return {
  sid: String(window.g_sessionID || ''),
  url: (window.g_rgProfileData && window.g_rgProfileData.url) || '',
  steamid: String(window.g_steamID || '')
};
"""


class ProfilePresetRestoreJob(UploadWorker):
    """按一条本地快照把展柜排版回挂到当前登录的 Steam 主页。"""

    def __init__(self, browser, preset):
        super().__init__([], browser, "")
        self.preset = preset
        self.restored = 0
        self.failed_slots = []

    def run(self):
        driver = None
        try:
            self._begin_profile_lock()
            self._driver = self._new_driver(keep_prompts=True)
            driver = self._driver
            driver.get("https://steamcommunity.com/my/")
            self._wait_for(
                lambda d: d.execute_script("""
                    return location.origin === 'https://steamcommunity.com'
                        && !!window.g_steamID
                        && window.g_rgProfileData?.steamid === window.g_steamID;
                """),
                300, "等待登录并进入自己的 Steam 主页。")
            self._check()

            info = driver.execute_script(_IDENTITY_JS) or {}
            sessionid = str(info.get("sid") or "").strip()
            if not sessionid:
                raise RuntimeError("未取到登录会话 sessionid，请重新登录后再切回。")
            profile_url = info.get("url") or ("/profiles/" + info.get("steamid", "") + "/")
            endpoint = showcase.endpoint(profile_url)

            slots = self.preset.get("slots") or {}
            total = len(slots)
            if total == 0:
                raise RuntimeError("这条快照没有可回挂的展柜槽位。")

            for index, (slot, rec) in enumerate(
                    sorted(slots.items(), key=lambda kv: int(kv[0]))):
                self._check()
                ctype = rec.get("type") or showcase.DEFAULT_SHOWCASE_TYPE
                params = showcase.build_config(
                    ctype,
                    rec.get("purchaseid", "0"),
                    int(slot),
                    rec.get("appid") or None,
                    rec.get("pfid"),
                    sessionid,
                )
                resp = driver.execute_script(_POST_JS, endpoint, urlencode(params)) or {}
                payload = showcase.parse_slot_json(resp.get("text"))
                if showcase.is_success(payload):
                    self.restored += 1
                else:
                    self.failed_slots.append(str(slot))
                self.progress_sig.emit(
                    int(100 * (index + 1) / total),
                    f"已回挂 {self.restored}/{total}")

            if self.failed_slots:
                raise RuntimeError(
                    f"{len(self.failed_slots)} 个槽位回挂失败：槽位 "
                    + ", ".join(self.failed_slots))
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
