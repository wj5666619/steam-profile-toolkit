"""Open the manager in an isolated, interactive Steam browser."""
from base64 import b64encode
from pathlib import Path

from wj5666619.common.paths import resource_path, workshop_manager_path
from wj5666619.services.workshop.uploaders import UploadWorker


class WorkshopManagerJob(UploadWorker):
    def __init__(self, browser):
        super().__init__([], browser, "")

    def _wait_for_close(self, driver):
        from selenium.common.exceptions import UnexpectedAlertPresentException

        while True:
            try:
                if not driver.execute_script("return !!document.getElementById('neko-workshop')"):
                    return
            except UnexpectedAlertPresentException:
                # Leave the confirmation prompt entirely under user control.
                pass
            self.msleep(700)

    def run(self):
        from selenium.common.exceptions import InvalidSessionIdException, NoSuchWindowException, TimeoutException
        from selenium.webdriver.support.ui import WebDriverWait

        error = ""
        driver = None
        try:
            self._begin_profile_lock()
            script = workshop_manager_path().read_text(encoding="utf-8")
            driver = self._new_driver(keep_prompts=True)
            driver.get("https://steamcommunity.com/my/")
            WebDriverWait(driver, 300).until(lambda d: d.execute_script("""
                return location.origin === 'https://steamcommunity.com'
                    && !!window.g_steamID && window.g_rgProfileData?.steamid === window.g_steamID;
            """))
            icon = Path(resource_path("data/resource/app.png"))
            logo = "data:image/png;base64," + b64encode(icon.read_bytes()).decode("ascii") if icon.is_file() else ""
            driver.execute_script(script, logo)
            self._wait_for_close(driver)
        except (NoSuchWindowException, InvalidSessionIdException):
            pass
        except TimeoutException:
            error = "等待登录超时，请在浏览器登录后进入自己的 Steam 社区主页。"
        except Exception as exc:
            error = str(exc).split("Stacktrace:")[0][:350]
        finally:
            if driver is not None:
                try:
                    driver.quit()
                except Exception:
                    pass
            self._close_profile()
            self._end_profile_lock()
            self.done_sig.emit(error)
