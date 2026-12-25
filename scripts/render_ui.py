"""离屏渲染五个页面 + 设置窗口，用来跟目标截图比对。

用法: python render_ui.py <输出目录> [主题键]
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath("."))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

out_dir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "shots")
theme = sys.argv[2] if len(sys.argv) > 2 else None
os.makedirs(out_dir, exist_ok=True)

app = QApplication([])
app.setStyle("Fusion")
try:
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
except Exception:
    pass

from wj5666619.app.shell import MainWindow
from wj5666619.ui.theme.apply import apply_theme, load_theme_pref

win = MainWindow()
win.resize(1076, 780)
win.show()
apply_theme(app, theme or load_theme_pref())

names = ["crop", "gif", "quint", "fetch", "upload"]
for i, name in enumerate(names):
    win.switch_mode(i)
    for _ in range(6):
        app.processEvents()
    p = win.grab()
    p.save(os.path.join(out_dir, "%d-%s.png" % (i + 1, name)))
    print("saved", name, p.width(), p.height())

# 设置窗口
from wj5666619.ui.dialogs.settings import SettingsDialog
dlg = SettingsDialog(win)
dlg.resize(840, 640)
dlg.show()
for _ in range(6):
    app.processEvents()
dlg.grab().save(os.path.join(out_dir, "6-settings.png"))
print("saved settings")
