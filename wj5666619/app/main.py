"""进程入口。

不负责：不含界面与业务。
调用方：`python -m wj5666619.app.main`（模块直跑）。"""

import os
import sys


from wj5666619.common import runtime
from wj5666619.common.log import _install_crash_handler
from wj5666619.common.paths import app_root_dir



def _load_qt_chinese(app):
    """加载 Qt 自带简体中文翻译：QColorDialog 的 OK/Cancel 等内置按钮变中文。

    开发态从 PySide6 安装目录取；打包态由打包脚本把 qm 放进内置资源根目录，
    统一用 common.runtime.find_bundled 查找翻译文件。
    加载失败也不影响主程序，保持 Qt 默认英文。
    """
    from PySide6.QtCore import QTranslator
    candidates = []
    bundled = runtime.find_bundled("qtbase_zh_CN.qm")
    if bundled:
        candidates.append(bundled)
    if not runtime.is_packed():
        try:
            import PySide6
            candidates.append(os.path.join(
                os.path.dirname(PySide6.__file__), "translations",
                "qtbase_zh_CN.qm"))
        except Exception:
            pass
    def _install(path):
        trans = QTranslator()
        if trans.load(path) and app.installTranslator(trans):
            # Qt 要求 translator 对象存活到 app 结束，挂到 app 上防止被 GC 回收
            app._zh_translator = trans
            return True
        return False

    for path in candidates:
        if os.path.exists(path) and _install(path):
            return
    # 回退：开发/打包都找不到的情况，再试 exe 同目录
    fallback = os.path.join(app_root_dir(), "qtbase_zh_CN.qm")
    if os.path.exists(fallback):
        _install(fallback)




def _set_app_user_model_id():
    """Windows 任务栏归组标识：未设置时任务栏可能按 PyInstaller 引导进程归类，
    显示成系统默认空白图标。设一个稳定 AppUserModelID 后，任务栏正确显示 exe 自带 logo。
    非 Windows 或调用失败一律静默，不影响启动。
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("wj5666619.SteamCanvas")
    except Exception:
        pass


def _force_dark_scheme(app):
    """把界面基色钉死在深色，不跟随系统浅色模式。

    经典 Steam 主题刻意不铺全局样式表（保持原生控件手感，也让局部深色样式原样生效），
    底色完全来自 Qt 的系统调色板。于是同一份程序：Windows 深色模式 → #1e1e1e 面板；
    Windows 浅色模式 → #f0f0f0 白底，配上一堆写死的深蓝按钮，成了白底深钮的混搭。
    v1.0 收到的两张对照截图就是这个差异，这里显式指定深色把两端拉齐。
    Qt 6.5 之前没有这个接口，取不到就保持原样，不影响其它主题（它们铺全套 QSS）。
    """
    hints = app.styleHints()
    if not hasattr(hints, "setColorScheme"):
        return
    try:
        from PySide6.QtCore import Qt
        hints.setColorScheme(Qt.ColorScheme.Dark)
    except Exception:
        pass




def main():
    # 引导程序已经完成解包，当前进程仍通过 runtime.bundle_dir() 读取资源。
    # 在 Qt、浏览器或其他子进程启动前清理，避免只覆盖部分打开网页的入口。
    if runtime.is_packed():
        runtime.clear_bundle_environment(os.environ)
    _install_crash_handler()   # 崩溃时把堆栈写到 exe 同目录 _crash_log.txt

    # 自检分支刻意放在 Qt 之前：--selftest-env 是用来回答"打包后外置资源找不
    # 找得到"的，如果界面模块本身有问题，不该连诊断都启动不了。
    #   --selftest-env  只查环境（路径、ffmpeg 来源），毫秒级，不联网、不起浏览器
    #   --selftest-net  环境 + 代理状态与三站连通性，联网但不起浏览器
    #   --selftest      环境 + selenium/驱动/扩展，慢
    if "--selftest-net" in sys.argv:
        from wj5666619.app.diagnostics import run_selftest
        run_selftest(with_selenium=False, with_net=True)
        return
    if "--selftest" in sys.argv or "--selftest-env" in sys.argv:
        from wj5666619.app.diagnostics import run_selftest
        run_selftest(with_selenium="--selftest" in sys.argv)
        return

    # Qt 与界面模块一律延迟导入：保证崩溃钩子先于 PySide6 加载
    from PySide6.QtWidgets import QApplication
    from wj5666619.app.shell import MainWindow
    from wj5666619.ui.theme.apply import apply_theme, load_theme_pref

    from wj5666619.app.web_bridge import Bridge,register
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QMessageBox
    link=next((v for v in sys.argv[1:] if v.startswith("wj5666619://")),"")
    app = QApplication([sys.argv[0]] if link else sys.argv)
    _set_app_user_model_id()
    try:
        from wj5666619.common.edition import AUTHOR
        if not AUTHOR:
            register()
    except OSError as e:
        QMessageBox.warning(None,"网站联动注册失败",str(e))
    if "--register-web" in sys.argv:
        return
    bridge=Bridge(app)
    if not bridge.start(link):
        return
    _load_qt_chinese(app)      # 内置对话框（颜色选择等）中文化
    app.setStyle("Fusion")
    _force_dark_scheme(app)    # 必须早于建窗口，否则已有控件不会重取调色板
    win = MainWindow()
    win.show()
    bridge.win=win
    QTimer.singleShot(0,bridge.process)
    apply_theme(app, load_theme_pref())   # 恢复上次选的主题（默认主题不改动任何样式）
    sys.exit(app.exec())


if __name__ == "__main__":
    sys.exit(main() or 0)
