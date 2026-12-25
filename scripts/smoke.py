"""拆分后的运行时冒烟测试（无需真实界面，offscreen 即可）。

用法: python scripts/smoke.py
覆盖：主窗口构造、五页切换、全部主题应用、对话框构造、关窗清理。
"""
import os
import sys
import traceback

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtWidgets import QApplication

app = QApplication([])

fails = []


def step(name, fn):
    try:
        fn()
        print(f"OK   {name}")
    except Exception as e:
        fails.append(name)
        print(f"FAIL {name}: {type(e).__name__}: {e}")
        traceback.print_exc(limit=4)


from wj5666619.app.shell import MainWindow
from wj5666619.ui.theme.apply import apply_theme
from wj5666619.ui.theme.palette import THEMES

win = None


def make_window():
    global win
    win = MainWindow()


step("构造 MainWindow", make_window)
step("五页切换", lambda: [win.switch_mode(i) for i in range(win.stack.count())])


def apply_all():
    for key in list(THEMES.keys()):
        apply_theme(app, key)
    apply_theme(app, "default" if "default" in THEMES else list(THEMES)[0])


step("应用全部主题", apply_all)


def open_settings():
    from wj5666619.ui.dialogs.settings import SettingsDialog
    d = SettingsDialog(win)
    d.close()


step("构造设置对话框", open_settings)


def open_templates():
    from wj5666619.ui.dialogs.text_templates import TextTemplateDialog
    d = TextTemplateDialog(win)
    d.close()


step("构造模板对话框", open_templates)


def open_previews():
    # 预览层：把样本图塞进预览控件，验证坐标换算不崩
    from PIL import Image
    img = Image.new("RGB", (600, 400), (20, 30, 40))
    win.preview.set_image(img) if hasattr(win.preview, "set_image") else None
    win.quint_preview.set_image(img) if hasattr(win.quint_preview, "set_image") else None


step("预览控件载入图像", open_previews)


def close_window():
    win.close()


step("关窗清理", close_window)

print()
if fails:
    print(f"{len(fails)} 项失败: {fails}")
    sys.exit(1)
print("冒烟全部通过 ✓")
