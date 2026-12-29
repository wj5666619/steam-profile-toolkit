"""作图坊文字工具：昵称字体转换、文字展示柜。

不负责：纯文本变换与图片渲染在 common / media 层；这里只搭界面与交互。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""

import os

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QColorDialog,
    QDoubleSpinBox,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common import fonts_text
from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image import text_showcase
from wj5666619.ui.paths import default_output_dir, saved_output_dir, remember_output_dir


def _to_pixmap(im: Image, view: int = 360) -> QPixmap:
    """RGBA PIL Image → 缩放后的 QPixmap（QImage 必须 .copy()，防 bytes 悬空）。"""
    rgba = im.convert("RGBA")
    qimg = QImage(rgba.tobytes("raw", "RGBA"), rgba.width, rgba.height,
                  QImage.Format_RGBA8888).copy()
    return QPixmap.fromImage(qimg).scaled(
        view, view, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def _contrast(rgba):
    """按底色明度返回可读的对比文字色（深底白字 / 浅底深字）。"""
    r, g, b = rgba[0], rgba[1], rgba[2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return (22, 30, 40, 255) if lum > 150 else (255, 255, 255, 255)


def _swatch_qss(rgba):
    """颜色按钮样式：填充用户所选色，文字与边框取对比中性色。"""
    r, g, b = rgba[0], rgba[1], rgba[2]
    fg = _contrast(rgba)
    fr, fg_, fb = fg[0], fg[1], fg[2]
    edge = f"rgba({fr},{fg_},{fb},.28)"
    return (f"QPushButton {{ background:rgb({r},{g},{b}); "
            f"color:rgb({fr},{fg_},{fb}); border:1px solid {edge}; "
            f"border-radius:8px; padding:6px 12px; }}")


def _export_image(im: Image, parent, base_name: str, title: str):
    """导出 PNG：默认名不重名，用户可改路径；返回是否保存成功。"""
    out_dir = saved_output_dir()
    suggested = unique_path(os.path.join(out_dir, base_name + ".png"))
    path, _ = QFileDialog.getSaveFileName(parent, title, suggested, "PNG (*.png)")
    if not path:
        return False
    try:
        im.convert("RGBA").save(path)
        remember_output_dir(os.path.dirname(path))
        from wj5666619.common import export_history
        export_history.record("PNG", base_name, path)
        return True
    except Exception as error:
        QMessageBox.warning(parent, "导出失败", describe(error))
        return False


# ============================================================ 昵称字体 =====
class FontsToolWidget(QWidget):
    """输入昵称，本地生成多种装饰字体，一键复制。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        card = QGroupBox("昵称字体")
        cl = QVBoxLayout(card)
        tip = QLabel("输入昵称，下面实时给出可直接复制的装饰字体；中文与表情保持原样。")
        tip.setWordWrap(True)
        cl.addWidget(tip)

        self.input = QLineEdit()
        self.input.setPlaceholderText("例如：SteamCanvas")
        self.input.textChanged.connect(self._refresh)
        cl.addWidget(self.input)

        self.results = QListWidget()
        self.results.setMinimumHeight(260)
        self.results.itemDoubleClicked.connect(lambda _: self._copy_selected())
        cl.addWidget(self.results, 1)

        row = QHBoxLayout()
        self.btn_copy = QPushButton("复制所选")
        self.btn_copy.setProperty("role", "primary")
        self.btn_copy.clicked.connect(self._copy_selected)
        row.addWidget(self.btn_copy)
        row.addStretch(1)
        cl.addLayout(row)
        root.addWidget(card, 1)
        self._refresh()

    def _refresh(self):
        self.results.clear()
        for _key, label, text in fonts_text.variants(self.input.text()):
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, text)
            item.setToolTip(text)
            # 展示名 + 结果文本并排，结果用次要色靠后
            self.results.addItem(item)
        self._reload_labels()

    def _reload_labels(self):
        for i in range(self.results.count()):
            item = self.results.item(i)
            text = item.data(Qt.UserRole)
            label = item.text()
            item.setText(f"{label}　{text}")

    def _copy_selected(self):
        item = self.results.currentItem()
        if item is None:
            QMessageBox.information(self, "提示", "先在列表里选一种字体。")
            return
        text = item.data(Qt.UserRole)
        if not text:
            return
        QApplication.clipboard().setText(text)
        self.btn_copy.setText("已复制 ✓")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1200, lambda: self.btn_copy.setText("复制所选"))


# ============================================================ 文字展示柜 =====
class ShowcaseToolWidget(QWidget):
    """多行文字排版成主页展示图：背景、颜色、对齐、行距、描边可调。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        # 左：参数与文字
        left = QGroupBox("文字与排版")
        ll = QVBoxLayout(left)

        self.lines = QPlainTextEdit()
        self.lines.setPlaceholderText("每行一条，例如：\n我的昵称\n简介状态\n第三行")
        self.lines.setMinimumHeight(120)
        self.lines.textChanged.connect(self._render)
        ll.addWidget(self.lines)

        opts = QHBoxLayout()
        opts.addWidget(QLabel("画布宽"))
        self.sp_w = QSpinBox(); self.sp_w.setRange(120, 1600); self.sp_w.setValue(600)
        self.sp_w.valueChanged.connect(self._render)
        opts.addWidget(self.sp_w)
        opts.addWidget(QLabel("高"))
        self.sp_h = QSpinBox(); self.sp_h.setRange(60, 1000); self.sp_h.setValue(220)
        self.sp_h.valueChanged.connect(self._render)
        opts.addWidget(self.sp_h)
        opts.addWidget(QLabel("字号"))
        self.sp_size = QSpinBox(); self.sp_size.setRange(0, 160); self.sp_size.setValue(0)
        self.sp_size.setToolTip("0 = 按画布宽度自适应")
        self.sp_size.valueChanged.connect(self._render)
        opts.addWidget(self.sp_size)
        ll.addLayout(opts)

        opts2 = QHBoxLayout()
        opts2.addWidget(QLabel("版式"))
        self.combo_layout = QComboBox()
        self.combo_layout.addItems(["纯文字", "卡片"])
        self.combo_layout.currentIndexChanged.connect(self._render)
        opts2.addWidget(self.combo_layout)
        opts2.addWidget(QLabel("对齐"))
        self.combo_align = QComboBox()
        self.combo_align.addItems(["居中", "左对齐", "右对齐"])
        self.combo_align.currentIndexChanged.connect(self._render)
        opts2.addWidget(self.combo_align)
        opts2.addWidget(QLabel("行距"))
        self.sp_spacing = QDoubleSpinBox(); self.sp_spacing.setRange(0.8, 3.0)
        self.sp_spacing.setSingleStep(0.1); self.sp_spacing.setValue(1.35)
        self.sp_spacing.valueChanged.connect(self._render)
        opts2.addWidget(self.sp_spacing)
        ll.addLayout(opts2)

        # 颜色按钮
        color_row = QHBoxLayout()
        self.btn_text_color = self._color_button("文字色", (233, 241, 248, 255))
        self.btn_bg_color = self._color_button("背景色", (20, 28, 38, 255))
        self.btn_stroke_color = self._color_button("描边色", (0, 0, 0, 255))
        color_row.addWidget(self.btn_text_color)
        color_row.addWidget(self.btn_bg_color)
        color_row.addWidget(self.btn_stroke_color)
        color_row.addStretch(1)
        ll.addLayout(color_row)

        opts3 = QHBoxLayout()
        self.chk_transparent = QCheckBox("透明背景")
        self.chk_transparent.toggled.connect(self._render)
        opts3.addWidget(self.chk_transparent)
        opts3.addWidget(QLabel("描边宽"))
        self.sp_stroke = QSpinBox(); self.sp_stroke.setRange(0, 12); self.sp_stroke.setValue(0)
        self.sp_stroke.valueChanged.connect(self._render)
        opts3.addWidget(self.sp_stroke)
        opts3.addStretch(1)
        ll.addLayout(opts3)

        row_btn = QHBoxLayout()
        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        row_btn.addWidget(self.btn_export)
        row_btn.addStretch(1)
        ll.addLayout(row_btn)
        root.addWidget(left, 1)

        # 右：预览
        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(360, 260)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 1)

        self._render()

    def _color_button(self, label, rgba):
        btn = QPushButton(label)
        btn.setCheckable(False)
        btn.setProperty("role", "swatch")
        btn._rgba = rgba
        btn.setStyleSheet(_swatch_qss(rgba))
        btn.clicked.connect(lambda _=False, b=btn: self._pick_color(b))
        return btn

    def _pick_color(self, btn):
        col = QColorDialog.getColor(QColor(*btn._rgba), self, btn.text())
        if not col.isValid():
            return
        btn._rgba = (col.red(), col.green(), col.blue(), 255)
        btn.setStyleSheet(_swatch_qss(btn._rgba))
        self._render()

    def _align_key(self):
        return ["center", "left", "right"][self.combo_align.currentIndex()]

    def _render(self):
        raw = [ln for ln in self.lines.toPlainText().splitlines()]
        if self.combo_layout.currentIndex() == 1:
            title = raw[0] if raw else ""
            subtitle = "\n".join(raw[1:])
            self._im = text_showcase.render_card(
                title, subtitle,
                {"width": self.sp_w.value(), "height": self.sp_h.value(),
                 "bg": None if self.chk_transparent.isChecked() else self.btn_bg_color._rgba,
                 "title_color": self.btn_text_color._rgba,
                 "align": self._align_key()})
            self.preview.setPixmap(_to_pixmap(self._im, 380))
            return
        lines = raw
        opts = {
            "width": self.sp_w.value(),
            "height": self.sp_h.value(),
            "color": self.btn_text_color._rgba,
            "align": self._align_key(),
            "line_spacing": self.sp_spacing.value(),
            "size": self.sp_size.value(),
            "stroke_color": self.btn_stroke_color._rgba,
            "stroke_width": self.sp_stroke.value(),
        }
        opts["bg"] = None if self.chk_transparent.isChecked() else self.btn_bg_color._rgba
        self._im = text_showcase.render_showcase(lines, opts)
        self.preview.setPixmap(_to_pixmap(self._im, 380))

    def _export(self):
        if not getattr(self, "_im", None):
            return
        if _export_image(self._im, self, "文字展示柜", "导出文字展示柜 PNG"):
            QMessageBox.information(self, "导出完成", "展示图已保存。")
