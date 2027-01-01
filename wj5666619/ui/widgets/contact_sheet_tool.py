"""批量缩略图联系表工具：多张图缩略成网格并标注序号，纯 UI 接线。

联系表在 media.image.contact_sheet；调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.contact_sheet import contact_sheet
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_html, empty_label

_COLS = (("3 列", 3), ("4 列", 4), ("5 列", 5), ("6 列", 6))
_THUMBS = (("80 px", 80), ("120 px", 120), ("160 px", 160))
_BG = (
    ("透明", (0, 0, 0, 0)),
    ("白", (255, 255, 255)),
    ("深灰", (40, 44, 52)),
    ("深蓝", (24, 36, 56)),
)


class ContactSheetToolWidget(QWidget):
    """追加多张图 → 列数 / 缩略尺寸 / 序号标注 / 底色 → 导出联系表 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("图片列表")
        ll = QVBoxLayout(left)
        self.list = QListWidget()
        ll.addWidget(self.list, 1)
        self.btn_add = QPushButton("添加图片")
        self.btn_add.clicked.connect(self._add)
        ll.addWidget(self.btn_add)
        self.btn_remove = QPushButton("移除选中")
        self.btn_remove.clicked.connect(self._remove_selected)
        ll.addWidget(self.btn_remove)
        self.btn_clear = QPushButton("清空列表")
        self.btn_clear.clicked.connect(self._clear)
        ll.addWidget(self.btn_clear)
        root.addWidget(left, 2)

        right = QGroupBox("联系表设置")
        rl = QVBoxLayout(right)

        rl.addWidget(QLabel("列数"))
        self.cols_combo = QComboBox()
        for name, val in _COLS:
            self.cols_combo.addItem(name, val)
        self.cols_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.cols_combo)

        rl.addWidget(QLabel("缩略尺寸"))
        self.thumb_combo = QComboBox()
        for name, val in _THUMBS:
            self.thumb_combo.addItem(name, val)
        self.thumb_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.thumb_combo)

        self.label_check = QCheckBox("标注序号")
        self.label_check.setChecked(True)
        self.label_check.toggled.connect(self._reflow)
        rl.addWidget(self.label_check)

        rl.addWidget(QLabel("底色"))
        self.bg_combo = QComboBox()
        for name, rgb in _BG:
            self.bg_combo.addItem(name, rgb)
        self.bg_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.bg_combo)

        self.preview = empty_label("暂无图片", "先在左侧添加图片")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)

        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        rl.addWidget(self.btn_export)
        root.addWidget(right, 1)

        self._images: list[Image.Image] = []
        self._result = None

    def _add(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "添加图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        for path in paths:
            try:
                with Image.open(path) as original:
                    im = ImageOps.exif_transpose(original).convert("RGBA")
            except Exception as error:
                QMessageBox.warning(self, "打开失败", f"{os.path.basename(path)}：{describe(error)}")
                continue
            self._images.append(im)
            self.list.addItem(os.path.basename(path))
        self._reflow()

    def _remove_selected(self):
        rows = sorted((self.list.row(item) for item in self.list.selectedItems()),
                      reverse=True)
        for row in rows:
            self.list.takeItem(row)
            del self._images[row]
        self._reflow()

    def _clear(self):
        self._images.clear()
        self.list.clear()
        self._reflow()

    def _reflow(self):
        if not self._images:
            self._result = None
            self.preview.setText(empty_html("暂无图片", "先在左侧添加图片"))
            return
        try:
            self._result = contact_sheet(
                self._images,
                cols=self.cols_combo.currentData(),
                thumb=self.thumb_combo.currentData(),
                labeled=self.label_check.isChecked(),
                background=self.bg_combo.currentData(),
            )
        except Exception as error:
            self._result = None
            self.preview.setText(describe(error))
            return
        self._show_preview()

    def _show_preview(self):
        img = self._result
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._result is None:
            QMessageBox.warning(self, "导出失败", "请先添加至少一张图片。")
            return
        out_dir = saved_output_dir()
        path = unique_path(os.path.join(out_dir, "contact_sheet.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出联系表", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "缩略图联系表", path)
            QMessageBox.information(self, "导出完成", "联系表图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
