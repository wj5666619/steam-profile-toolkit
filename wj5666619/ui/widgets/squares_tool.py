"""工坊方块工具：多张图各自裁成方砖，可选边框，打包 ZIP（纯 UI 接线）。

裁砖在 media.image.workshop_squares；打包在 media.image.icon_pack。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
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
from wj5666619.media.image.icon_pack import pack_panels
from wj5666619.media.image.workshop_squares import make_squares
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_html, empty_label

_SIZES = (("150 × 150", 150), ("184 × 184", 184), ("245 × 245", 245))
_FRAMES = (("无框", None), ("白", "#ffffff"), ("金", "#d4af37"), ("蓝", "#66a3d2"))


class SquaresToolWidget(QWidget):
    """添加多张图 → 方砖尺寸 / 边框 → 打包 ZIP。"""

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
        root.addWidget(left, 2)

        right = QGroupBox("方块设置")
        rl = QVBoxLayout(right)
        rl.addWidget(QLabel("方砖尺寸"))
        self.size_combo = QComboBox()
        for name, val in _SIZES:
            self.size_combo.addItem(name, val)
        self.size_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.size_combo)

        rl.addWidget(QLabel("边框"))
        self.frame_combo = QComboBox()
        for name, val in _FRAMES:
            self.frame_combo.addItem(name, val)
        self.frame_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.frame_combo)

        self.preview = empty_label("暂无图片", "先在左侧添加图片")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(260, 260)
        rl.addWidget(self.preview, 1)

        self.btn_export = QPushButton("打包 ZIP")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        rl.addWidget(self.btn_export)
        root.addWidget(right, 1)

        self._images: list[Image.Image] = []
        self._tiles = []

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

    def _reflow(self):
        if not self._images:
            self._tiles = []
            self.preview.setText(empty_html("暂无图片", "先在左侧添加图片"))
            return
        frame = self.frame_combo.currentData()
        self._tiles = make_squares(
            self._images,
            size=self.size_combo.currentData(),
            frame_color=frame,
            frame_width=8 if frame else 0,
            radius=12 if frame else 0,
        )
        self._show_preview()

    def _show_preview(self):
        if not self._tiles:
            return
        img = self._tiles[0]
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            260, 260, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if not self._tiles:
            QMessageBox.warning(self, "导出失败", "请先添加至少一张图片。")
            return
        out_dir = saved_output_dir()
        path = unique_path(os.path.join(out_dir, "workshop_squares.zip"))
        path, _ = QFileDialog.getSaveFileName(self, "打包方块 ZIP", path, "ZIP (*.zip)")
        if not path:
            return
        try:
            pack_panels(self._tiles, path, prefix="square")
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("ZIP", "工坊方块", path)
            QMessageBox.information(self, "导出完成", f"已打包 {len(self._tiles)} 块方砖。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
