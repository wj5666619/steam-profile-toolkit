"""主页快照任务：打开自己的 Steam 主页，读回当前展柜槽位并存成本地预设。

真机（DOM 槽位选择器、登录态、回挂槽位）需在已登录桌面浏览器验证；
离线只校验快照构造与存盘。本模块不碰 image 层。
调用方：ui.pages.upload_page
"""
from wj5666619.common.net import describe
from wj5666619.services.workshop import profile_preset
from wj5666619.services.workshop import profiles
from wj5666619.services.workshop.uploaders import UploadWorker

# 收集展柜预览里所有槽位的 data-slotjson（与工坊管理器扩展同一套属性）
_SLOT_JS = """
return Array.from(document.querySelectorAll('[data-slotjson]'))
  .map(function (e) { return e.getAttribute('data-slotjson'); });
"""


class ProfilePresetJob(UploadWorker):
    """读回当前主页展柜排版，追加为一条本地快照；不改动线上主页。"""

    def __init__(self, browser, name=None):
        super().__init__([], browser, "")
        self.name = name
        self.snapshot = None

    def run(self):
        driver = None
        try:
            self._begin_profile_lock()
            self._driver = self._new_driver(keep_prompts=True)
            driver = self._driver
            driver.get("https://steamcommunity.com/my/edit/showcases")
            self._wait_for(
                lambda d: d.execute_script("""
                    return location.origin === 'https://steamcommunity.com'
                        && !!window.g_steamID
                        && window.g_rgProfileData?.steamid === window.g_steamID;
                """),
                300, "等待登录并进入自己的 Steam 主页展柜设置。")
            self._check()
            identity = profiles.identify(driver)
            slotjsons = driver.execute_script(_SLOT_JS) or []
            self.snapshot = profile_preset.build_snapshot(identity, slotjsons, self.name)
            saved = profile_preset.add_preset(self.snapshot)
            if saved is None:
                raise RuntimeError("快照保存失败，请重试。")
            self.snapshot = saved
            self.progress_sig.emit(100, "快照已保存")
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
