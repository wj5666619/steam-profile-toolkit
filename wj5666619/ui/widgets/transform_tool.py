"""图片变换工具：旋转 / 翻转 / 平铺纹理，导出 PNG。

纯 UI 接线；变换在 media.image.transform，平铺在 media.image.tile。
调用方：ui.pages.guide_page（作图坊菜单入口）。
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
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.transform import apply_transform
from wj5666619.media.image.tile import tile_image
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


_OPS = (
    ("顺时针 90°", "rot90"),
    ("逆时针 90°", "rot270"),
    ("旋转 180°", "rot180"),
    ("水平翻转", "flip_h"),
    ("垂直翻转", "flip_v"),
    ("自定义角度", "rotate"),
)
_GRIDS = (
    ("原图 1×1", 1, 1),
    ("2×2", 2, 2),
    ("3×3", 3, 3),
    ("2×3", 2, 3),
)


class TransformToolWidget(QWidget):
    """旋转 / 翻转 / 平铺：选图 → 选变换 → （可选平铺）→ 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("变换设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("变换"))
        self.op_combo = QComboBox()
        for name, key in _OPS:
            self.op_combo.addItem(name, key)
        self.op_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.op_combo)

        ll.addWidget(QLabel("角度（自定义）"))
        self.angle_spin = QSpinBox()
        self.angle_spin.setRange(0, 360)
        self.angle_spin.setSuffix("°")
        self.angle_spin.setValue(45)
        self.angle_spin.valueChanged.connect(self._reflow)
        ll.addWidget(self.angle_spin)

        self.tile_check = QCheckBox("平铺为纹理")
        self.tile_check.toggled.connect(self._reflow)
        ll.addWidget(self.tile_check)

        ll.addWidget(QLabel("平铺网格"))
        self.grid_combo = QComboBox()
        for name, cols, rows in _GRIDS:
            self.grid_combo.addItem(name, (cols, rows))
        self.grid_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.grid_combo)

        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无图片", "选择或拖入图片后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._source = None
        self._result = None
        self.src_path = ""

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        try:
            with Image.open(path) as original:
                self._source = ImageOps.exif_transpose(original).convert("RGBA")
            self.src_path = path
        except Exception as error:
            QMessageBox.warning(self, "打开失败", describe(error))
            return
        self._reflow()

    def _reflow(self):
        if self._source is None:
            return
        op = self.op_combo.currentData()
        result = apply_transform(self._source, op, angle=self.angle_spin.value())
        if self.tile_check.isChecked():
            cols, rows = self.grid_combo.currentData()
            result = tile_image(result, cols, rows)
        self._result = result
        self._show_preview()

    def _show_preview(self):
        img = self._result
        # QImage 必须 .copy()：临时 bytes 被回收后悬空会崩在 paintEvent。
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._result is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "transform"
        path = unique_path(os.path.join(out_dir, f"{stem}_transform.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出变换图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "图片变换", path)
            QMessageBox.information(self, "导出完成", "图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
