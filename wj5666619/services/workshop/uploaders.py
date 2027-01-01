"""Selenium 上传流程（作品/工坊/指南）。

不负责：不感知界面；暂为 QThread，属待改造技术债。
调用方：app.diagnostics、UI"""

import os
import re

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.common.paths import resource_path, workshop_skin_path
from wj5666619.media.geometry import QUINT_MAX_BYTES
from wj5666619.services.workshop import profiles
from wj5666619.services.workshop.constants import BUNDLED_EXTENSION_DIR
from wj5666619.services.workshop.constants import CHAT_UPLOADER_ID
from wj5666619.services.workshop.constants import CHAT_WORKSHOP_URL
from wj5666619.services.workshop.constants import STEAM_GIF_EXTENSION_ID
from wj5666619.services.workshop.constants import STEAM_GIF_EXTENSION_STORE
from wj5666619.services.workshop.constants import WORKSHOP_URL



class UploadWorker(QThread):
    """创意工坊上传：逆向 SteamVideoCut_260816 的 upload.pyc 逻辑。
    用 Selenium 打开工坊新建页 → 等用户手动登录 → 逐个文件：重新打开编辑页、
    传文件、填标题、勾协议、JS 写 appid、点提交、等成功响应。全程可取消。

    selenium 在 worker 线程里跑是安全的（无 Qt 对象）；所有 UI 更新走信号。"""
    log_sig = Signal(str)
    progress_sig = Signal(int, str)   # 百分比, 状态文字
    done_sig = Signal(str)            # 错误文本，空串=成功

    # 插件 content.js: const WORKSHOP_STEAM_TITLE = " ᠌᠌ ᠌᠌ ᠌᠌ ᠌᠌ ᠌᠌ ᠌";
    # 蒙古文空白符绕过 Steam 的标题校验——工坊标题必须是这种"看不见"的字，
    # 用普通「前缀_序号」会被 Steam 判成 artwork。
    WORKSHOP_TITLE = " ᠌᠌ ᠌᠌ ᠌᠌ ᠌᠌ ᠌᠌ ᠌"

    def __init__(self, paths, browser, title_prefix, mode="workshop"):
        super().__init__()
        self.paths = list(paths)
        self.browser = browser.lower()
        self.title_prefix = title_prefix.strip()
        self.mode = mode if mode in ("art", "workshop") else "workshop"
        self._cancelled = False
        self._driver = None
        self._tmpdir = None   # 艺术作品模式的旧字段临时目录，结束后清理
        self._profile_folder = None  # 浏览器持久 profile 目录（登录态留存，结束只清缓存）
        self._profile_lock = None    # profiles.exclusive 单实例锁（跨进程防并发抢目录）

    def _prepare_upload_file(self, p, idx):
        """工坊模式：给 GIF 做临时副本并把末字节 0x21 还原成标准 0x3B。

        根因（复刻插件 content.js 第 758 行）：
            shouldPatchGifTrailer = isGif && selectedType !== "workshop"
        插件在工坊模式刻意【不打】0x21 补丁，保持 GIF 标准 0x3B 结尾。
        而我们的五等分切割生成时已把末字节写死 0x21（给艺术展柜用），
        原样上传就会被 Steam 判成 artwork → 全跑进「艺术展柜」。

        这里只在上传时做临时副本，原文件一个字节都不动。
        非 GIF / 末字节已是 0x3B / 读取失败：原样返回，绝不中断上传。
        """
        from pathlib import Path
        src = str(Path(p).resolve())
        if not src.lower().endswith(".gif"):
            return src
        try:
            with open(src, "rb") as f:
                f.seek(-1, os.SEEK_END)
                last = f.read(1)
            if last != b"\x21":
                return src   # 已是标准 0x3B 或异常格式，不乱动
            if not self._tmpdir:
                return src   # 没有临时目录兜底时不冒险
            dst = os.path.join(self._tmpdir, f"{idx:02d}_{os.path.basename(src)}")
            with open(src, "rb") as f:
                data = f.read()
            with open(dst, "wb") as f:
                f.write(data[:-1] + b"\x3b")   # 0x21 → 0x3B
            self.log_sig.emit("  已还原 GIF 末字节 0x21→0x3B（临时副本，原文件不变）")
            return dst
        except Exception as e:
            self.log_sig.emit(f"  末字节还原跳过（直接用原文件）：{e}")
            return src

    def _workshop_title(self, i):
        """工坊标题：复刻插件 getUploadTitle 的蒙古文空白符规则。
        第 1 个用常量本身，之后追加序号（插件 index 0-based，我们 i 1-based）。"""
        if i == 1:
            return self.WORKSHOP_TITLE
        return f"{self.WORKSHOP_TITLE} {i}"

    def cancel(self):
        """取消：只置标志。等待循环每 50ms 检查一次，会立刻响应。
        不要在这里调 WebDriver —— 本方法在 UI 线程执行，浏览器已关时
        execute_script 会阻塞住整个界面。"""
        self._cancelled = True

    def _check(self):
        if self._cancelled:
            raise RuntimeError("已取消")

    def _wait_for(self, cond, timeout, timeout_msg):
        """可取消的轮询等待，替代死等式 WebDriverWait。
        每 50ms 检查：①取消标志 ②浏览器是否还开着 ③条件是否满足。
        用户手动关掉浏览器时立刻抛错，不再熬到超时。"""
        from selenium.common.exceptions import WebDriverException
        import time as _time
        d = self._driver
        deadline = _time.monotonic() + timeout
        while True:
            if self._cancelled:
                raise RuntimeError("已取消")
            try:
                if not d.window_handles:      # 浏览器窗口全关了
                    raise RuntimeError("浏览器已被关闭，上传已中止。")
                r = cond(d)
                if r:
                    return r
            except RuntimeError:
                raise
            except WebDriverException as e:
                # session 失效 / 连接断开（浏览器被关的典型表现）
                raise RuntimeError("浏览器已被关闭或连接断开，上传已中止。") from e
            if _time.monotonic() >= deadline:
                raise RuntimeError(timeout_msg)
            _time.sleep(0.05)

    def _wait_soft(self, cond, timeout):
        """容忍超时的可取消轮询：超时返回 False，取消/浏览器关闭照样抛错。
        用于「等预览」这类超时也不算失败的阶段（workshop 页未必有预览图）。"""
        from selenium.common.exceptions import WebDriverException
        import time as _time
        d = self._driver
        deadline = _time.monotonic() + timeout
        while True:
            if self._cancelled:
                raise RuntimeError("已取消")
            try:
                if not d.window_handles:
                    raise RuntimeError("浏览器已被关闭，上传已中止。")
                r = cond(d)
                if r:
                    return True
            except RuntimeError:
                raise
            except WebDriverException as e:
                raise RuntimeError("浏览器已被关闭或连接断开，上传已中止。") from e
            if _time.monotonic() >= deadline:
                return False
            _time.sleep(0.05)

    def _remember_identity(self, driver):
        """登录后在社区页识别账号并落凭证；识别不到不影响上传主流程。

        凭证只用于下次启动时核对账号一致性；登录态本身由持久 profile 目录留存。
        账号与本机已保存不一致时仅告警，不拦截（换号场景由用户自行确认）。
        """
        try:
            identity = profiles.identify(driver)
            if not identity:
                return
            existing = profiles.account(self.browser)
            if existing and existing.get("id") != identity["id"]:
                self.log_sig.emit(
                    f"  提示：当前账号 {identity.get('name') or identity['id']} "
                    f"与本机已保存账号 {existing.get('name') or existing['id']} 不一致。")
            profiles.save(self._profile_folder, identity)
            self.log_sig.emit(f"  已记住本机登录：{identity.get('name') or identity['id']}")
        except Exception as e:
            self.log_sig.emit(f"  账号识别跳过（不影响上传）：{e}")

    def _close_profile(self):
        """收尾清理持久 profile：已落凭证只清可再生缓存，未存凭证则丢弃临时 profile。

        绝不整目录删除已保存的登录态；缓存目录由 profiles.trim 统一清理。
        """
        folder = self._profile_folder
        if not folder:
            return
        try:
            if profiles.account(self.browser):
                profiles.trim(folder)
            else:
                profiles.discard_unconfirmed(folder)
        except Exception:
            pass
        self._profile_folder = None

    def _begin_profile_lock(self):
        """获取浏览器单实例锁：同一浏览器同时只允许一个登录/上传任务。

        跨进程 msvcrt 文件锁，避免上一任务残留进程与新任务抢同一持久目录
        （本次实测：两个实例同时启动会互相顶替退出）。锁冲突抛 RuntimeError。
        """
        self._profile_lock = profiles.exclusive(self.browser)
        self._profile_lock.__enter__()

    def _end_profile_lock(self):
        """释放单实例锁；未持有则跳过。"""
        if self._profile_lock is not None:
            try:
                self._profile_lock.__exit__(None, None, None)
            except Exception:
                pass
            self._profile_lock = None

    # ------------------------------------------------- 点击：别被视口和浮层坑 ----
    @staticmethod
    def _enlarge_window(driver, force=False):
        """把浏览器放到最大。

        Steam Chat 的上传面板贴在页面底部，窗口一矮，面板底部的按钮就会
        落在视口外；Selenium 算出的点击点是元素中心，中心越出视口就会抛
        ElementClickInterceptedException（"not clickable at point (x, y)"）。
        实测同一份代码有人能传、有人不能，差的只是窗口高度和系统缩放，
        跟浏览器版本无关。"""
        try:
            if force:
                driver.set_window_size(1600, 1100)
            else:
                driver.maximize_window()
        except Exception:
            try:
                driver.set_window_size(1600, 1100)
            except Exception:
                pass

    # 诊断：按钮中心点的位置，以及它到底被谁盖住了
    _JS_BLOCKER = r"""
    const el = arguments[0];
    const r = el.getBoundingClientRect();
    const x = Math.round(r.left + r.width / 2);
    const y = Math.round(r.top + r.height / 2);
    const vw = window.innerWidth, vh = window.innerHeight;
    if (r.width === 0 || r.height === 0) return {where: 'invisible'};
    if (x < 0 || y < 0 || x > vw || y > vh)
        return {where: 'outside', x: x, y: y, vw: vw, vh: vh,
                rect: [Math.round(r.left), Math.round(r.top),
                       Math.round(r.width), Math.round(r.height)]};
    const hit = document.elementFromPoint(x, y);
    if (!hit || el.contains(hit) || hit.contains(el)) return null;
    const cs = getComputedStyle(hit);
    return {where: 'covered', tag: hit.tagName, id: hit.id,
            cls: String(hit.className || '').slice(0, 80),
            pos: cs.position, z: cs.zIndex,
            text: (hit.innerText || '').replace(/\s+/g, ' ').slice(0, 60)};
    """

    # 让遮挡物临时「点击穿透」：不动它的位置、外观，只交出鼠标命中。
    # 比直接 display:none 安全得多——Steam 的布局一点都不变。
    _JS_PIERCE = r"""
    const el = arguments[0];
    const r = el.getBoundingClientRect();
    const x = Math.round(r.left + r.width / 2);
    const y = Math.round(r.top + r.height / 2);
    if (x < 0 || y < 0 || x > window.innerWidth || y > window.innerHeight) return '';
    const names = [];
    for (let i = 0; i < 3; i++) {
        const hit = document.elementFromPoint(x, y);
        if (!hit || el.contains(hit) || hit.contains(el)) break;
        hit.style.setProperty('pointer-events', 'none', 'important');
        hit.setAttribute('data-sn-pierced', '1');
        names.push(hit.tagName + (hit.id ? '#' + hit.id : ''));
    }
    return names.join(' > ');
    """

    def _unpierce(self):
        """把临时交出鼠标命中的元素还回去。点完就恢复，页面留给用户正常操作。"""
        try:
            self._driver.execute_script(
                "document.querySelectorAll('[data-sn-pierced]').forEach(function(e){"
                "e.style.removeProperty('pointer-events');"
                "e.removeAttribute('data-sn-pierced');});")
        except Exception:
            pass

    def _click_trusted(self, el, label="按钮"):
        """点扩展里的按钮，必须是浏览器认可的真实点击（isTrusted=true）。

        扩展的代码检查 event.isTrusted，所以 JS 的 arguments[0].click()
        不能用。但原生 click() 又很脆：只保证元素"部分可见"就开始点中心点，
        窗口矮一点、系统缩放 125% 就会报 element not clickable。
        这里按「滚到正中 → 放窗口 → 真实鼠标事件」逐级退让，
        每一级都把原因写进日志，用户报错时能直接看出是被谁挡的。
        """
        from selenium.common.exceptions import (
            ElementClickInterceptedException, ElementNotInteractableException,
            StaleElementReferenceException, WebDriverException)

        last = None
        for attempt in range(1, 4):
            self._check()
            try:
                # 滚到视口正中间：Selenium 默认的滚动只保证有一点点可见，
                # 按钮中心照样可能被底部那条固定栏压住
                self._driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center', inline:'center'});", el)
            except WebDriverException:
                pass
            try:
                el.click()
                self._unpierce()
                return
            except (ElementClickInterceptedException, ElementNotInteractableException,
                    StaleElementReferenceException) as e:
                last = e
                first = str(e).splitlines()[0][:160] if str(e) else e.__class__.__name__
                self.log_sig.emit(f"点击{label}第 {attempt} 次没成功：{first}")

            try:
                info = self._driver.execute_script(self._JS_BLOCKER, el)
            except WebDriverException:
                info = None
            if not info:
                continue   # 已经看不出遮挡了，直接再试一次

            if info.get("where") == "outside":
                self.log_sig.emit(
                    f"{label}的中心点在视口外（{info.get('x')},{info.get('y')} / "
                    f"窗口 {info.get('vw')}x{info.get('vh')}），把窗口放大重试。")
                self._enlarge_window(self._driver, force=True)
            elif info.get("where") == "invisible":
                self.log_sig.emit(f"{label}尺寸为 0，可能被折叠或还没渲染完，稍等重试。")
            else:
                self.log_sig.emit(
                    f"{label}被挡住了：{info.get('tag')}#{info.get('id')}"
                    f".{info.get('cls')} position={info.get('pos')} "
                    f"z={info.get('z')} 文字“{info.get('text')}”")
                # 首选：让遮挡物临时交出鼠标命中，按钮立刻就能点到。
                # 不隐藏、不挪位置，Steam 的布局一点不变。
                pierced = ""
                try:
                    pierced = self._driver.execute_script(self._JS_PIERCE, el) or ""
                except WebDriverException:
                    pierced = ""
                if pierced:
                    self.log_sig.emit(f"已让 {pierced} 临时穿透点击，再试一次。")
                    import time as _t2
                    _t2.sleep(0.15)
                    continue
                # 再退一步：真实鼠标事件。isTrusted 依然是 true，扩展不会拒绝
                try:
                    from selenium.webdriver.common.action_chains import ActionChains
                    ActionChains(self._driver).move_to_element(el).click().perform()
                    self._unpierce()
                    self.log_sig.emit(f"已用鼠标事件点到{label}。")
                    return
                except Exception as e2:
                    last = e2
                    self.log_sig.emit(
                        f"鼠标事件也没成功：{str(e2).splitlines()[0][:120]}")
            import time as _t
            _t.sleep(0.4)

        reason = str(last).splitlines()[0] if last and str(last) else "未知原因"
        raise RuntimeError(
            f"点不到{label}：{reason}\n"
            "多半是浏览器窗口太小，上传面板被页面底部挡住了。"
            "可以关掉这次上传，把浏览器窗口拉大（或按 F11 全屏）后重新点上传；"
            "如果每次都这样，请把运行日志发给我。")

    def _force_workshop_fields(self):
        """在页面 MAIN world 强写创意工坊隐藏字段；字段不存在则自动创建。
        复刻国外插件 content.js 的 applyWorkshopFieldsDirect。
        【关键】必须在塞文件之前调用——否则 Steam 的 file.onchange 会先把
        文件按普通「艺术作品」处理，之后改字段也来不及了。"""
        self._check()
        d = self._driver
        js = r"""
        (function(){
          var form = document.querySelector('#SubmitItemForm')
            || document.querySelector("form[name='SubmitItemForm']")
            || document.querySelector("form[action*='sharedfiles']")
            || document.querySelector('form');
          var setOne = function(selector, name, value){
            var els = Array.prototype.slice.call(document.querySelectorAll(selector));
            var created = false;
            if (!els.length && form){
              var inp = document.createElement('input');
              inp.type='hidden'; inp.name=name; inp.id=name;
              form.appendChild(inp); els=[inp]; created=true;
            }
            els.forEach(function(el){
              try {
                el.value=String(value); el.setAttribute('value', String(value));
                el.dispatchEvent(new Event('input',{bubbles:true}));
                el.dispatchEvent(new Event('change',{bubbles:true}));
              } catch(e){}
            });
            return els.length;
          };
          var jqOk=false;
          try {
            var jq = window.$J || window.jQuery;
            if (jq){
              jq('[name=consumer_app_id]').val(480);
              jq('[name=file_type]').val(0);
              jq('[name=visibility]').val(0);
              jqOk=true;
            }
          } catch(e){}
          return {
            jq: jqOk,
            appid: setOne('[name=consumer_app_id], #consumer_app_id, [name=ConsumerAppID], #ConsumerAppID', 'consumer_app_id', 480),
            fileType: setOne('[name=file_type], #file_type', 'file_type', 0),
            visibility: setOne('[name=visibility], #visibility', 'visibility', 0)
          };
        })()
        """
        return d.execute_script(js)

    def _apply_artwork_js(self):
        """艺术作品模式：执行用户提供的两段 Steam 控制台代码。
        ① 覆盖 v_trim 让标题不被裁剪，标题填「空格+换行+126个制表符」
           → Steam 艺术展柜靠这个空白标题把图片当成主页大背景；
        ② 尺寸设 image_width=1000 / image_height=1 并移除 id
           → 避免 Steam 前端脚本回写尺寸，GIF 才能正常动起来。
        用 execute_script 在页面 MAIN world 跑，$J 就是 Steam 的 jQuery。"""
        self._check()
        d = self._driver
        js = (
            "try{"
            "v_trim=_=>{return _};"
            "$J('#title').val(' \\n'+Array.from(Array(126),_=>'\\t').join(''));"
            "$J('#image_width').val(1000).attr('id','');"
            "$J('#image_height').val(1).attr('id','');"
            "}catch(e){}"
        )
        d.execute_script(js)

    @staticmethod
    def _is_upload_success_url(url):
        """创意工坊提交成功的 URL：filedetails?id=xxx 或 fileuploadsuccess=数字。
        后者即使页面标题是 Error 也算成功（插件注释里点破的假阴性）。"""
        import re
        u = str(url or "")
        if "steamcommunity.com/sharedfiles/filedetails/" not in u.lower():
            return False
        return bool(re.search(r"[?&]id=\d+", u) or re.search(r"fileuploadsuccess=\d+", u))

    def _find_submit(self, d, By):
        """定位提交按钮：优先 onclick 含 SubmitItem（插件原版方式，改版后仍有效），
        再退回 4 种 CSS 选择器兜底。"""
        # 1) onclick 直接匹配
        try:
            els = d.find_elements(By.CSS_SELECTOR,
                "a[href='#'][onclick*='SubmitItem'], button[onclick*='SubmitItem'], "
                "input[onclick*='SubmitItem']")
            if els:
                return els[0]
            for el in d.find_elements(By.CSS_SELECTOR, "[onclick]"):
                try:
                    if "SubmitItem(" in (el.get_attribute("onclick") or ""):
                        return el
                except Exception:
                    pass
        except Exception:
            pass
        # 2) CSS 选择器兜底
        for by, sel in (
            (By.CSS_SELECTOR, "#SubmitItemForm button[type='submit']"),
            (By.CSS_SELECTOR, "#SubmitItemForm input[type='submit']"),
            (By.CSS_SELECTOR, "#SubmitItemForm a.btn_green_white_innerfade"),
            (By.XPATH, "//*[@id='SubmitItemForm']/div[6]/a[2]"),
        ):
            els = d.find_elements(by, sel)
            if els:
                return els[0]
        return None

    @staticmethod
    def _find_chat_extension_dir():
        """定位 Steam GIF Uploader 扩展目录（解压态，含 manifest.json）。

        【v1.1 变更】优先用随安装包分发的内置副本
        （data/resource/extension/steam-gif-uploader）。
        v1.0 只认用户浏览器里装过的那份，没装过的人一上传就报
        「未找到 Steam GIF Uploader 扩展」——1.0 首发后的真实事故。
        现在扩展跟着程序走，用户机器上什么都不用装。

        查找顺序：
          1. 环境变量 STEAM_GIF_EXTENSION_DIR（手动指定，调试/换机用）
          2. 内置副本
          3. 浏览器里已安装的（Chrome / Edge / Chromium 的 Default 配置）
        返回扩展目录绝对路径；三处都没有才返回 None。"""
        import glob

        def has_manifest(base):
            """base 本身或它的第一层子目录里有 manifest.json 就算命中。"""
            if not base or not os.path.isdir(base):
                return None
            if os.path.isfile(os.path.join(base, "manifest.json")):
                return base
            for d in sorted(glob.glob(os.path.join(base, "*")), reverse=True):
                if os.path.isfile(os.path.join(d, "manifest.json")):
                    return d
            return None

        # 1) 环境变量优先（排障时能临时指向任意副本）
        env = os.environ.get("STEAM_GIF_EXTENSION_DIR", "").strip()
        if env:
            found = has_manifest(env)
            if found:
                return found

        # 2) 内置副本：安装包自带，永远存在
        bundled = has_manifest(resource_path(BUNDLED_EXTENSION_DIR))
        if bundled:
            return bundled

        # 3) 用户自己装过的（旧行为，保留兜底）
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            for browser_part in (
                r"Google\Chrome\User Data",
                r"Microsoft\Edge\User Data",
                r"Chromium\User Data",
            ):
                base = os.path.join(local, browser_part, "Default", "Extensions",
                                    STEAM_GIF_EXTENSION_ID)
                found = has_manifest(base)
                if found:
                    return found
        return None

    @staticmethod
    def _find_local_driver(browser):
        """找本机已缓存的浏览器驱动，显式传给 webdriver 以跳过 Selenium Manager 联网。

        Selenium Manager 每次启动都会连 googlechromelabs.github.io 检查版本，
        国内网络 TLS 握手失败时要空等 ~40 秒才回退缓存，表现就是「一直卡住」。
        缓存里的驱动即使差一个 build 号也能正常驱动浏览器，直接复用即可。
        返回绝对路径；找不到返回 None（此时才退回 Selenium Manager 自动匹配）。"""
        import glob
        sub = "chromedriver" if browser == "chrome" else "msedgedriver"
        exe = "chromedriver.exe" if browser == "chrome" else "msedgedriver.exe"
        # 环境变量可手动指定（换机器 / 便携驱动时用）
        # 兼容旧变量名 STEAMCROPPER_*（老用户环境里可能已经设过）
        manual = (os.environ.get("WJ5666619_" + sub.upper(), "").strip()
                  or os.environ.get("STEAMCROPPER_" + sub.upper(), "").strip())
        if manual and os.path.isfile(manual):
            return manual
        cands = []
        # Selenium Manager 默认缓存：~/.cache/selenium/<sub>/win64/<version>/<exe>
        cache = os.path.join(os.path.expanduser("~"), ".cache", "selenium", sub, "win64")
        cands.extend(glob.glob(os.path.join(cache, "*", exe)))
        # 程序目录外置驱动（分发时可随 data 带上，给没有缓存的用户兜底）
        cands.append(resource_path(os.path.join("data", "resource", "drivers", exe)))
        cands = [p for p in cands if os.path.isfile(p)]
        if not cands:
            return None
        return sorted(cands, reverse=True)[0]   # 版本号大的优先

    def _spawn_driver(self, cls, opt, service):
        """用指定驱动启动；本地驱动不兼容时自动回退 Selenium Manager 联网匹配。"""
        if service is not None:
            try:
                return cls(options=opt, service=service)
            except Exception as e:
                try:
                    self.log_sig.emit(f"本地驱动不匹配（{str(e)[:100]}），尝试自动匹配...")
                except Exception:
                    pass
        return cls(options=opt)

    @staticmethod
    def _find_browser_exe(browser):
        """找 chrome.exe / msedge.exe 的绝对路径；找不到返回 None。

        v1.0 启动浏览器前没有任何预检：设置里选了 Chrome 但机器上只装了 Edge 时，
        Selenium 会抛一段英文报错（session not created），用户完全看不懂。
        这里提前探一下，好在关闭浏览器前就把人话说清楚。"""
        import shutil

        rels = {
            "chrome": (r"Google\Chrome\Application\chrome.exe", "chrome.exe"),
            "edge": (r"Microsoft\Edge\Application\msedge.exe", "msedge.exe"),
        }
        rel, exe = rels.get(browser, ("", ""))
        if not rel:
            return None
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                     os.environ.get("LOCALAPPDATA", "")):
            if not base:
                continue
            p = os.path.join(base, rel)
            if os.path.isfile(p):
                return p
        # 非标准安装位置（便携版 / 自定义目录）交给 PATH 兜底
        return shutil.which(exe) or None

    def _new_driver(self, extension_dir=None, *, keep_prompts=False):
        """按原版：Edge/Chrome，page_load_strategy='eager' 加快加载。
        优先用本机缓存驱动（跳过联网检查，秒开）；没有缓存才让 Selenium Manager 匹配。

        extension_dir 非空时以「加载解压扩展」方式启动，并把同一扩展加入白名单；
        这样聊天页里由扩展注入的上传器（MAIN world 脚本）才会运行。"""
        from selenium import webdriver
        if self.browser == "edge":
            from selenium.webdriver.edge.options import Options as Opt
        elif self.browser == "chrome":
            from selenium.webdriver.chrome.options import Options as Opt
        else:
            raise RuntimeError("不支持的浏览器：" + self.browser)
        # 【v1.1】启动前先确认浏览器真的装了，否则报人话
        if not self._find_browser_exe(self.browser):
            name = "Chrome" if self.browser == "chrome" else "Edge"
            other = "Edge" if self.browser == "chrome" else "Chrome"
            raise RuntimeError(
                f"这台电脑上没找到 {name} 浏览器。\n"
                f"请先安装 {name}，或者到设置里把上传用的浏览器换成 {other} 再试。")
        opt = Opt()
        opt.page_load_strategy = "eager"
        # 浏览器不读 urllib 代理：显式透传，否则国内直连 Steam 社区超时。
        from wj5666619.common import net
        proxy = net.browser_proxy_server()
        if proxy:
            opt.add_argument("--proxy-server=" + proxy)
        if keep_prompts:
            opt.unhandled_prompt_behavior = "ignore"
        # 持久 profile：登录态/凭证留存到本机专用目录，下次上传免重复扫码。
        # 目录由 profiles 统一寻址（Chrome/Edge 分目录），并套缓存/同步/密码管理精简参数。
        self._profile_folder = profiles.directory(self.browser)
        profiles.configure(opt, self._profile_folder)
        # 只加最小必要参数：不能加 headless（要用户手动登录），不禁用 JS
        try:
            opt.add_argument("--disable-blink-features=AutomationControlled")
        except Exception:
            pass
        # 显式指定本地缓存驱动，避免 Selenium Manager 联网检查卡 40 秒
        service = None
        driver_exe = self._find_local_driver(self.browser)
        if driver_exe:
            try:
                if self.browser == "chrome":
                    from selenium.webdriver.chrome.service import Service as Svc
                else:
                    from selenium.webdriver.edge.service import Service as Svc
                service = Svc(executable_path=driver_exe)
                self.log_sig.emit(f"使用本地驱动：{os.path.basename(os.path.dirname(driver_exe))}")
            except Exception:
                service = None
        if extension_dir and self.browser == "chrome":
            # Chrome 137+（品牌版，实测 158）会直接忽略 --load-extension，
            # 只能走浏览器级 CDP 的 Extensions.loadUnpacked。
            # 需要独立 user-data-dir（持久目录已由 configure 套好）+ 调试端口拿 ws 地址。
            opt.add_argument("--remote-debugging-port=0")
            driver = self._spawn_driver(webdriver.Chrome, opt, service)
            try:
                self._load_extension_via_cdp(driver, extension_dir, str(self._profile_folder))
            except Exception:
                try:
                    driver.quit()
                except Exception:
                    pass
                raise
            return driver

        if extension_dir:
            # Edge 仍支持 --load-extension，两个参数要一起加。
            opt.add_argument(f"--disable-extensions-except={extension_dir}")
            opt.add_argument(f"--load-extension={extension_dir}")
        if self.browser == "edge":
            return self._spawn_driver(webdriver.Edge, opt, service)
        return self._spawn_driver(webdriver.Chrome, opt, service)

    @staticmethod
    def _load_extension_via_cdp(driver, extension_dir, profile_dir):
        """Chrome 137+ 加载解压扩展：从浏览器级 WebSocket 调 Extensions.loadUnpacked。
        Selenium 的 execute_cdp_cmd 是页面级 session，调用这个浏览器域方法会失败。"""
        import json
        import time
        import urllib.request
        import websocket  # websocket-client，已加入 PyInstaller hiddenimports

        port_file = os.path.join(profile_dir, "DevToolsActivePort")
        for _ in range(50):
            if os.path.isfile(port_file):
                break
            time.sleep(0.1)
        if not os.path.isfile(port_file):
            raise RuntimeError("无法读取 Chrome 调试端口，扩展加载失败。")
        with open(port_file, encoding="utf-8") as f:
            port = f.readline().strip()
        version = json.load(urllib.request.urlopen(
            f"http://127.0.0.1:{port}/json/version", timeout=10))
        ws = websocket.create_connection(version["webSocketDebuggerUrl"], timeout=20)
        try:
            ws.send(json.dumps({
                "id": 1,
                "method": "Extensions.loadUnpacked",
                "params": {"path": os.path.abspath(extension_dir)},
            }))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") != 1:
                    continue
                if "error" in msg:
                    raise RuntimeError("Chrome 加载扩展失败：" + str(msg["error"]))
                if not (msg.get("result") or {}).get("id"):
                    raise RuntimeError("Chrome 未返回扩展 ID，扩展加载失败。")
                return msg["result"]["id"]
        finally:
            ws.close()

    # -------------------------------------------------- 创意工坊聊天上传器 ----
    def _chat_shadow(self):
        """拿到扩展在 Steam Chat 页注入的上传器 shadowRoot。
        扩展脚本在 MAIN world 里创建 #sp-video-uploader 并 attachShadow，
        Selenium 4 可以直接通过 host.shadow_root 操作里面的 #files / #upload。"""
        try:
            from selenium.webdriver.common.by import By
            els = self._driver.find_elements(By.ID, CHAT_UPLOADER_ID)
            if not els:
                return None
            return els[0].shadow_root
        except Exception:
            return None

    def _chat_wait(self, cond, timeout, msg):
        """可取消的 shadow DOM 等待；cond 收到 shadowRoot，返回非空即通过。
        cond 里主动抛的 RuntimeError（例如 Steam 报错）要原样传给上层。"""
        from selenium.common.exceptions import WebDriverException

        def wrapped(drv):
            try:
                s = self._chat_shadow()
                if s is None:
                    return None
                return cond(s)
            except RuntimeError:
                raise
            except WebDriverException:
                raise
            except Exception:
                return None

        return self._wait_for(wrapped, timeout, msg)

    def _run_workshop_chat(self, paths):
        """创意工坊：驱动 Steam Chat 上传器（与用户手点插件完全一条路）。

        为什么不再走 edititem 表单：Valve 已把 consumer_app_id / file_type
        签进艺术表单，网页表单改字段只会得到 artwork（已实测两次）。
        插件现在用 chat 上传器走 Steam CM，file_type=0 由 Steam 自己指定，
        所以这里也不再改 GIF 末字节——用户实测 0x21 的文件用插件可正常进工坊。"""
        from selenium.webdriver.common.by import By
        from pathlib import Path

        # 扩展的队列上限就是 5 个文件、单文件 <5MB，提前拦住免得在页面里报错
        if len(paths) > 5:
            raise RuntimeError("创意工坊（聊天上传器）最多一次 5 个文件，请分批上传。")
        for p in paths:
            if os.path.getsize(p) >= QUINT_MAX_BYTES:
                raise RuntimeError(f"文件超过 Steam 5MB 上限：{os.path.basename(p)}")

        ext_dir = self._find_chat_extension_dir()
        if not ext_dir:
            # v1.1 正常永远走不到这里：扩展跟着安装包走。
            # 走到这儿只有一种可能——data 目录被删了或被安全软件清了。
            raise RuntimeError(
                "找不到内置的上传组件（data/resource/extension/steam-gif-uploader）。\n"
                "正常情况下安装包自带这份组件，不需要你在浏览器里装任何插件。"
                "出现这个提示，多半是安装目录里的 data 文件夹被删掉或被安全软件清理了——"
                "重新安装一次本程序即可恢复。\n"
                f"扩展 ID：{STEAM_GIF_EXTENSION_ID}\n"
                f"（如果你确实想手动装：{STEAM_GIF_EXTENSION_STORE}）")

        self.log_sig.emit("创意工坊：改用 Steam 聊天上传器（插件同款路线）")
        self.log_sig.emit(f"加载扩展：{ext_dir}")
        self.log_sig.emit("正在启动浏览器，请在弹出的窗口里手动登录 Steam 并完成 Steam Guard。")
        self.progress_sig.emit(5, "启动浏览器")
        self._driver = self._new_driver(ext_dir)
        d = self._driver
        d.get(CHAT_WORKSHOP_URL)
        # 打开就把窗口放到最大：Steam Chat 的上传面板贴在页面底部，窗口一矮，
        # 面板里的按钮就落在视口外，后面点它必报 element not clickable。
        self._enlarge_window(d)

        # 1) 等聊天页注入上传器。未登录时 Steam 会先跳登录页，
        #    用户手动登录后回到聊天页，扩展脚本才会运行。
        self.log_sig.emit("等待登录 + Steam Chat 上传器出现（最多 5 分钟）...")
        self._chat_wait(
            lambda s: s.find_elements(By.CSS_SELECTOR, "#files") or None,
            300, "等待 Steam 登录 / 聊天上传器超时（5 分钟）。")
        self._check()
        self._remember_identity(d)

        # 登录跳转可能重建上传器。只在提交前恢复队列，提交后绝不重试发布。
        from selenium.common.exceptions import (
            DetachedShadowRootException, StaleElementReferenceException,
        )
        try:
            skin = Path(workshop_skin_path()).read_text(encoding="utf-8")
        except OSError:
            skin = ""
            self.log_sig.emit("未找到 SteamCanvas 界面，继续使用原上传页。")

        from urllib.parse import parse_qs, urlsplit
        target = urlsplit(CHAT_WORKSHOP_URL)
        joined = "\n".join(str(Path(p).resolve()) for p in paths)
        expected = sorted(Path(p).name for p in paths)
        queued_root = None
        ready_rows = None

        def prepare(s):
            nonlocal queued_root, ready_rows
            try:
                if s.id != queued_root:
                    page = urlsplit(d.current_url)
                    if ((page.scheme, page.netloc, page.path) != (target.scheme, target.netloc, target.path)
                            or parse_qs(page.query).get("steamprofile_video") != ["workshop"]):
                        return None
                    inputs = s.find_elements(By.CSS_SELECTOR, "#files:not([disabled])")
                    if not inputs:
                        return None
                    if s.find_elements(By.CSS_SELECTOR, "#list .file"):
                        raise RuntimeError("上传器已有其他文件，已停止自动上传。")
                    if skin:
                        try:
                            d.execute_script(skin)
                        except Exception as exc:
                            self.log_sig.emit(f"未能加载 SteamCanvas 界面（{type(exc).__name__}）")
                    self._check()
                    inputs[0].send_keys(joined)
                    queued_root, ready_rows = s.id, None
                    self.log_sig.emit(f"已自动选入 {len(paths)} 个文件，正在检查队列。")
                    self.progress_sig.emit(30, "已选文件")
                errors = s.find_elements(By.CSS_SELECTOR, "#status.error")
                if errors and errors[0].text:
                    raise RuntimeError("文件检查失败：" + errors[0].text[:200])
                rows = s.find_elements(By.CSS_SELECTOR, "#list .file .name")
                ids = [row.id for row in rows]
                if ready_rows is not None and ready_rows != ids:
                    raise RuntimeError("文件队列已更改，已停止自动上传。")
                if len(rows) != len(expected):
                    return None
                if ready_rows is None:
                    if sorted(r.get_property("textContent") for r in rows) != expected:
                        raise RuntimeError("上传器中的文件与客户端选择不一致，已停止自动上传。")
                    ready_rows = ids
                    self.log_sig.emit("文件已就绪，Steam 连接成功后将自动上传，无需拖入文件。")
                    self.progress_sig.emit(45, "等待 Steam 连接")
                if not s.find_elements(By.CSS_SELECTOR, "#connection[data-connected='true']"):
                    return None
                buttons = s.find_elements(By.CSS_SELECTOR, "#upload:not([disabled])")
                if buttons and s.find_elements(By.CSS_SELECTOR, "#recovery:not([hidden])"):
                    raise RuntimeError("请先确认上传器中的 Steam 账号和连接提示，已停止自动上传。")
                return buttons[0] if buttons else None
            except (DetachedShadowRootException, StaleElementReferenceException):
                return None

        upload_btn = self._chat_wait(
            prepare, 180, "未能就绪。请检查 Steam 登录状态、上传器连接和文件队列。")
        self._check()

        # 5) 点扩展自己的上传按钮。必须是 WebDriver 的真实点击：
        #    扩展代码检查 event.isTrusted，JS 的 .click() 会被拒绝。
        #    用 _click_trusted：窗口矮 / 被底部栏压住时会自动放大、重试，
        #    不再直接抛 element not clickable 给用户看。
        self.log_sig.emit("开始上传到创意工坊展柜（Steam Cloud + 发布）...")
        self.progress_sig.emit(60, "正在上传")
        self._click_trusted(upload_btn, "上传按钮")

        # 6) 等成功面板 #success 出现；期间把每行 done 状态折算成进度，
        #    并在扩展弹出 recovery 面板时立刻把错误文本报出来。
        self.last_chat_status = ""

        def wait_done(s):
            rows = s.find_elements(By.CSS_SELECTOR, "#list .file")
            done = sum(1 for r in rows
                       if (r.get_attribute("data-state") or "") == "done")
            self.progress_sig.emit(60 + done * 35 // max(1, len(paths)),
                                   f"已上传 {done}/{len(paths)}")
            if s.find_elements(By.CSS_SELECTOR, "#success:not([hidden])"):
                return True
            rec = s.find_elements(By.CSS_SELECTOR, "#recovery:not([hidden])")
            if rec:
                text = " ".join(rec[0].text.split())
                if text:
                    raise RuntimeError("Steam 上传器报错：" + text[:300])
            st = s.find_elements(By.CSS_SELECTOR, "#status")
            if st:
                txt = " ".join(st[0].text.split())
                if txt and txt != self.last_chat_status:
                    self.last_chat_status = txt
                    self.log_sig.emit("  " + txt[:160])
            return None

        self._chat_wait(wait_done, 600,
                        "等待 Steam 上传完成超时（10 分钟）。请到创意工坊展柜确认结果；"
                        "重复上传同一文件 Steam 会拒绝以防重复。")
        self._check()
        self.progress_sig.emit(100, "完成")
        self.log_sig.emit(f"全部 {len(paths)} 个文件已上传到创意工坊展柜。")
        self.log_sig.emit("最后一步：到 Steam 个人资料 →「我的创意工坊展柜」里勾选这些文件并保存。")
        self.done_sig.emit("")

    def run(self):
        from selenium.webdriver.common.by import By
        from pathlib import Path
        import time as _time

        total = len(self.paths)
        try:
            self._begin_profile_lock()
            if not self.paths or any(not os.path.isfile(p) for p in self.paths):
                raise RuntimeError("请先拖入需要上传的 GIF / 图片文件。")

            # ★ 创意工坊走全新路线：Steam Chat 上传器（插件同款）。
            # 下面的 edititem 表单代码只留给「艺术作品」模式；工坊不再改 GIF 末字节。
            if self.mode == "workshop":
                self._run_workshop_chat(self.paths)
                return

            self.log_sig.emit(f"正在启动 {self.browser} 浏览器...")
            self.progress_sig.emit(2, "启动浏览器")
            self._driver = self._new_driver()
            d = self._driver
            self.log_sig.emit("请在弹出的浏览器里手动登录 Steam 并完成 Steam Guard。")
            self.progress_sig.emit(5, "等待手动登录（最多 5 分钟）")

            # 打开工坊新建页 → 未登录会跳到登录页；登录后回到编辑页出现 file 上传框
            d.get(WORKSHOP_URL)
            self._wait_for(lambda drv: drv.find_elements(By.ID, "file"),
                           300, "等待 Steam 登录超时（5 分钟）。")
            self._check()
            self._remember_identity(d)
            self.log_sig.emit("检测到登录完成，开始上传。")

            title_selectors = [
                (By.CSS_SELECTOR, "#title"),
                (By.CSS_SELECTOR, "input.titleField"),
                (By.CSS_SELECTOR, "input[name='title']"),
            ]
            is_art = (self.mode == "art")
            self.log_sig.emit(f"上传模式：{'艺术作品' if is_art else '创意工坊'}")

            for i, p in enumerate(self.paths, 1):
                self._check()
                base = 5 + (i - 1) * 90 // total
                self.progress_sig.emit(base, f"正在上传第 {i}/{total} 个")
                self.log_sig.emit(f"[{i}/{total}] {os.path.basename(p)}")

                # 原版：从第 2 个起重新打开编辑页（每个文件单独建一个条目）
                if i > 1:
                    d.get(WORKSHOP_URL)
                    self._wait_for(lambda drv: drv.find_elements(By.ID, "file"),
                                   30, "页面加载超时，未找到上传框。")
                self._check()

                if not is_art:
                    # ★ 创意工坊（复刻国外插件）：必须在塞文件【之前】强写工坊字段。
                    # Steam 的 file.onchange 会先把文件当普通「艺术作品」处理，
                    # 等提交时再改 appid 就晚了——这正是「传到艺术作品」的根因。
                    self._force_workshop_fields()
                    self.log_sig.emit("  已预设 appid=480 / file_type=0（防止被当成艺术作品）")

                # 1) 传文件：给 file input 塞绝对路径。
                #    工坊模式先用临时副本把 GIF 末字节 0x21 还原成标准 0x3B；
                #    艺术作品模式保持原样（0x21 正是艺术展柜需要的）。
                file_input = d.find_element(By.ID, "file")
                upload_path = (self._prepare_upload_file(p, i) if not is_art
                               else str(Path(p).resolve()))
                file_input.send_keys(upload_path)

                if is_art:
                    # 艺术作品：勾条款后反复执行用户给的两段控制台代码。
                    # 覆盖 v_trim + 空白标题 + 尺寸 1000×1（去掉 id 防回写）。
                    terms_els = self._wait_for(
                        lambda drv: drv.find_elements(By.ID, "agree_terms"),
                        15, "未找到同意条款复选框。")
                    terms = terms_els[0]
                    if not terms.is_selected():
                        d.execute_script("arguments[0].click();", terms)
                    self.log_sig.emit("  等待预览并应用艺术作品标题/尺寸...")
                    self._wait_soft(
                        lambda drv: drv.find_elements(
                            By.CSS_SELECTOR,
                            "#PreviewImage, #previewImage, .js-pagedpreview"),
                        12)
                    self._check()
                    # Steam 前端会回写，反复执行确保生效
                    for retry in range(6):
                        self._apply_artwork_js()
                        _time.sleep(0.4)
                        self._check()
                    self.log_sig.emit("  已设置空白标题 + 尺寸 1000×1")
                else:
                    # 2) 填标题：插件的蒙古文空白符（两段式，避免 change 事件覆盖）
                    #    普通「前缀_序号」会被 Steam 判成 artwork，必须用空白符绕过校验
                    ws_title = self._workshop_title(i)
                    title = None
                    for by, sel in title_selectors:
                        els = d.find_elements(by, sel)
                        if els:
                            title = els[0]
                            break
                    if title is not None:
                        title.clear()
                        title.send_keys(ws_title)

                    # 3) 勾同意条款（_wait_for 返回列表，必须取 [0]）
                    terms_els = self._wait_for(
                        lambda drv: drv.find_elements(By.ID, "agree_terms"),
                        15, "未找到同意条款复选框。")
                    terms = terms_els[0]
                    if not terms.is_selected():
                        d.execute_script("arguments[0].click();", terms)

                    # 4) 塞文件后再次强写字段
                    self._force_workshop_fields()

                    # 5) 等预览图出现再提交（GIF 异步处理，超时也继续）
                    self.log_sig.emit("  等待 Steam 生成预览（GIF 处理较慢）...")
                    self._wait_soft(
                        lambda drv: drv.find_elements(
                            By.CSS_SELECTOR,
                            "#PreviewImage, #previewImage, .js-pagedpreview"),
                        12)
                    self._check()

                    # 6) 反复重设字段 + 标题（0.4s×6 次）
                    for retry in range(6):
                        self._force_workshop_fields()
                        _time.sleep(0.4)
                        self._check()
                    if title is not None:
                        d.execute_script(
                            "arguments[0].value=arguments[1];"
                            "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));"
                            "arguments[0].dispatchEvent(new Event('change',{bubbles:true}));",
                            title, ws_title)
                    self._check()

                    # 7) 提交前最后一次强写
                    self._force_workshop_fields()

                # 8) 点提交（onclick 含 SubmitItem 优先，CSS 兜底）
                submit = self._find_submit(d, By)
                if submit is None:
                    raise RuntimeError("Steam 页面结构已变化，未找到提交按钮。")
                previous_url = d.current_url
                d.execute_script("arguments[0].click();", submit)

                # 9) 等成功 URL（filedetails?id= 或 fileuploadsuccess=数字）
                self._wait_for(
                    lambda drv, prev=previous_url: (
                        drv.current_url != prev
                        and self._is_upload_success_url(drv.current_url)),
                    60, f"第 {i} 个文件提交后未收到成功响应。")
                _time.sleep(0.5)
                self.progress_sig.emit(5 + i * 90 // total,
                                       f"第 {i}/{total} 个已提交")
                self.log_sig.emit(f"[{i}/{total}] 提交成功")

            self.progress_sig.emit(100, "完成")
            self.log_sig.emit(f"全部 {total} 个文件已上传完成。")
            self.done_sig.emit("")
        except Exception as e:
            # 浏览器中途被关时 selenium 抛的英文异常，统一成中文提示
            msg = str(e)
            if self._cancelled:
                msg = "已取消"
            elif any(k in msg for k in ("session", "window", "connection", "WebDriverException")):
                msg = "浏览器已被关闭或连接断开，上传已中止。"
            self.done_sig.emit(msg)
        finally:
            try:
                if self._driver is not None:
                    self._driver.quit()
            except Exception:
                pass
            self._driver = None
            # _tmpdir 是艺术模式 GIF 副本的临时目录，结束后删除；持久 profile 见 _close_profile
            if self._tmpdir:
                try:
                    import shutil
                    shutil.rmtree(self._tmpdir, ignore_errors=True)
                except Exception:
                    pass
                self._tmpdir = None
            self._close_profile()
            self._end_profile_lock()




class GuideUploadWorker(UploadWorker):
    """上传指南：按 Steam 页面 DOM 锚点走完整流程，不依赖按钮文字。

    复用 UploadWorker 的浏览器启动、可取消等待和清理逻辑。
    页面中英文都可能，所以只用 id / name / href 里的 JS 函数 / URL 定位。
    """
    GUIDE_URL = "https://steamcommunity.com/sharedfiles/editguide/?appid=760"
    url_sig = Signal(str)          # 发布成功后的最终指南链接

    def __init__(self, browser, title, description, gif_path, temp_path=""):
        super().__init__([gif_path], browser, title, mode="art")
        self.guide_title_text = (title or "").strip()
        self.guide_desc_text = description or ""
        self.gif_path = os.path.abspath(gif_path)
        self.temp_path = temp_path          # 上传透明背景时生成的临时副本，用完删
        self.guide_id = ""

    @staticmethod
    def _guide_id_from_url(url):
        m = re.search(r"[?&]id=(\d+)", str(url or ""))
        return m.group(1) if m else ""

    def _click_css(self, selector, what, timeout=25):
        """按 CSS 找按钮并用 JS 点击；找不到就报带步骤名的错误。"""
        from selenium.webdriver.common.by import By
        els = self._wait_for(
            lambda drv: drv.find_elements(By.CSS_SELECTOR, selector),
            timeout, f"未找到{what}（{selector}）。")
        self._check()
        self._driver.execute_script("arguments[0].click();", els[0])
        return els[0]

    def _set_by_js(self, selector, value):
        """写输入框并派发 input/change，兼容 Steam 前端校验脚本。"""
        from selenium.webdriver.common.by import By
        els = self._wait_for(
            lambda drv: drv.find_elements(By.CSS_SELECTOR, selector),
            15, f"未找到输入框（{selector}）。")
        self._check()
        self._driver.execute_script(
            "arguments[0].value=arguments[1];"
            "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));"
            "arguments[0].dispatchEvent(new Event('change',{bubbles:true}));",
            els[0], value)
        return els[0]

    def _wait_guide_form(self, timeout):
        """等到创建指南表单出现；未登录时会停在 Steam 登录页。"""
        from selenium.webdriver.common.by import By
        return self._wait_for(
            lambda drv: drv.find_elements(By.ID, "SubmitGuideForm"),
            timeout, "指南创建页加载超时，未找到表单。")

    def run(self):
        from selenium.webdriver.common.by import By
        import time as _time

        try:
            self._begin_profile_lock()
            self._check()
            if not os.path.isfile(self.gif_path):
                raise RuntimeError("待上传的 GIF 不存在，请重新选择图片。")
            if not self.guide_title_text:
                raise RuntimeError("请先填写指南标题。")

            self.log_sig.emit(f"正在启动 {self.browser} 浏览器...")
            self.progress_sig.emit(2, "启动浏览器")
            self._driver = self._new_driver()
            d = self._driver

            # ---- 0) 先用艺术作品上传页触发 Steam 登录 ----
            # editguide 页面本身不会主动弹登录框，必须先用这个入口（一打开就跳登录），
            # 和艺术作品上传用同一个网址、同一个登录完成判据（出现 #file 上传框）。
            self.log_sig.emit("请在弹出的浏览器里扫码登录 Steam（最多 5 分钟）。")
            self.progress_sig.emit(5, "等待扫码登录")
            d.get(WORKSHOP_URL)
            self._wait_for(lambda drv: drv.find_elements(By.ID, "file"),
                           300, "等待 Steam 扫码登录超时（5 分钟）。")
            self._check()
            self._remember_identity(d)
            self.log_sig.emit("检测到登录完成，正在跳转到指南创建页...")

            # ---- 1) 登录后再跳转到指南创建页 ----
            d.get(self.GUIDE_URL)
            self._wait_guide_form(60)
            self._check()
            self.log_sig.emit("已登录，开始填写指南基本信息。")

            # ---- 2) 标题 / 描述 / 封面图 / 版权声明 → 保存并继续 ----
            self.progress_sig.emit(12, "填写基本信息")
            self._set_by_js("#title", self.guide_title_text[:128])
            self._set_by_js("#description", self.guide_desc_text[:8000])
            file_input = self._wait_for(
                lambda drv: drv.find_elements(By.ID, "file"),
                15, "未找到封面图上传框。")[0]
            file_input.send_keys(self.gif_path)
            # GIF 的 onchange 会异步写 image_width/height，等它算完再提交
            self._wait_soft(
                lambda drv: (
                    drv.find_elements(By.ID, "image_width")
                    and drv.find_element(By.ID, "image_width").get_attribute("value") not in ("0", "")
                ), 8)
            _time.sleep(0.5)
            own = self._wait_for(
                lambda drv: drv.find_elements(By.ID, "ownership_check"),
                15, "未找到版权声明复选框。")[0]
            if not own.is_selected():
                d.execute_script("arguments[0].click();", own)
            self._check()
            self.log_sig.emit("已填标题/描述，已上传封面图并勾选版权声明。")
            prev = d.current_url          # 必须在点击前存，否则跳转判断永远不成立
            self._click_css("a[href*='SubmitGuide()']", "保存并继续按钮")
            self._wait_for(
                lambda drv, p=prev: (
                    drv.current_url != p and "manageguide" in drv.current_url.lower()),
                60, "保存基本信息后未进入指南内容页。")
            self.guide_id = self._guide_id_from_url(d.current_url)
            self.log_sig.emit(f"基本信息已保存（指南 ID：{self.guide_id or '未捕获'}）。")

            # ---- 3) 添加一个部分 ----
            self.progress_sig.emit(30, "添加章节")
            self._click_css("a[href*='AddNewSubSection()']", "添加部分按钮")
            self._wait_for(
                lambda drv: drv.find_elements(
                    By.CSS_SELECTOR, "#sortable_sub_sections .editGuideTOCSection"),
                30, "添加章节后未出现新章节。")
            self.log_sig.emit("已添加一个新章节。")

            # ---- 4) 编辑此部分 ----
            self.progress_sig.emit(45, "编辑章节")
            self._click_css(
                "#sortable_sub_sections .editGuideTOCSectionControls "
                "a[href*='editguidesubsection']",
                "编辑此部分按钮")
            self._wait_for(
                lambda drv: (
                    "editguidesubsection" in drv.current_url.lower()
                    and drv.find_elements(By.CSS_SELECTOR,
                                          "#EditGuideSubSectionContents #description")),
                30, "未进入章节编辑页。")
            self.log_sig.emit("已进入章节编辑页。")

            # ---- 5) 控制台代码 + Save ----
            self.progress_sig.emit(60, "设置空白章节标题并保存")
            js = ("v_trim=_=>{return _},"
                  "$J('#title').val(' \\n'+Array.from(Array(126),_=>'\\t').join(''));")
            for _ in range(2):
                d.execute_script(js)
                _time.sleep(0.2)
                self._check()
            try:
                n = d.execute_script("return $J('#title').val().length;")
            except Exception:
                n = 0
            if not n or n < 120:
                raise RuntimeError("空白章节标题写入失败，页面脚本可能尚未加载完。")
            self.log_sig.emit(f"空白章节标题已写入（长度 {n}）。")
            self._click_css("a[href*='ValidateEditSubSectionForm']", "章节保存按钮")
            self._wait_soft(
                lambda drv: drv.find_elements(By.ID, "ContentsSavedTime"), 5)
            _time.sleep(1.5)          # 等 AJAX 保存落库
            self._check()
            self.log_sig.emit("章节已保存。")

            # ---- 6) Preview Guide ----
            self.progress_sig.emit(75, "预览指南")
            prev = d.current_url
            self._click_css(
                "a[href*='filedetails/'][href*='preview=true']",
                "预览指南按钮")
            self._wait_for(
                lambda drv, p=prev: (
                    drv.current_url != p and "filedetails" in drv.current_url.lower()),
                45, "未进入指南预览页。")
            self.log_sig.emit("已进入指南预览页。")

            # ---- 7) 发布指南 ----
            self.progress_sig.emit(90, "发布指南")
            prev = d.current_url          # 必须在点击前存，否则跳转判断永远不成立
            self._click_css("a[href*='PublishGuide()']", "发布指南按钮")
            self._wait_for(
                lambda drv, p=prev: (
                    drv.current_url != p
                    and "filedetails" in drv.current_url.lower()
                    and "preview=true" not in drv.current_url.lower()),
                60, "发布后未跳转到正式指南页。")
            final_url = d.current_url
            if not self.guide_id:
                self.guide_id = self._guide_id_from_url(final_url)
            self.url_sig.emit(final_url)
            self.progress_sig.emit(100, "完成")
            self.log_sig.emit(f"指南已发布：{final_url}")
            self.done_sig.emit("")

        except Exception as e:
            msg = str(e)
            if self._cancelled:
                msg = "已取消"
            elif any(k in msg for k in ("session", "window", "connection", "WebDriverException")):
                msg = "浏览器已被关闭或连接断开，上传已中止。"
            self.done_sig.emit(msg)
        finally:
            try:
                if self._driver is not None:
                    self._driver.quit()
            except Exception:
                pass
            self._driver = None
            if getattr(self, "temp_path", ""):
                try:
                    os.remove(self.temp_path)
                except Exception:
                    pass
                self.temp_path = ""
            self._close_profile()
            self._end_profile_lock()
