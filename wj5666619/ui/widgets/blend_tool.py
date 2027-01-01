"""图层混合工具：底图叠加前景图，选混合模式 / 不透明度 / 位置，导出 PNG。

纯 UI 接线；混合在 media.image.blend。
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
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.blend import MODES, blend_layers
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_MODE_CN = {
    "normal": "正常",
    "multiply": "正片叠底",
    "screen": "滤色",
    "darken": "变暗",
    "lighten": "变亮",
}
_POSITIONS = ("左上", "居中", "右下")
_SCALES = ("原图", "半幅", "铺满")


class BlendToolWidget(QWidget):
    """图层混合：底图 + 前景图 → 模式 / 不透明度 / 位置 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("混合设置")
        ll = QVBoxLayout(left)

        self.btn_base = QPushButton("选择底图")
        self.btn_base.clicked.connect(lambda: self._open("base"))
        ll.addWidget(self.btn_base)

        self.btn_fg = QPushButton("选择前景图")
        self.btn_fg.clicked.connect(lambda: self._open("fg"))
        ll.addWidget(self.btn_fg)

        ll.addWidget(QLabel("混合模式"))
        self.mode_combo = QComboBox()
        for key in MODES:
            self.mode_combo.addItem(_MODE_CN[key], key)
        self.mode_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.mode_combo)

        ll.addWidget(QLabel("不透明度"))
        self.opacity_combo = QComboBox()
        for v in (25, 50, 75, 100):
            self.opacity_combo.addItem(f"{v}%", v / 100.0)
        self.opacity_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.opacity_combo)

        ll.addWidget(QLabel("位置"))
        self.pos_combo = QComboBox()
        for name in _POSITIONS:
            self.pos_combo.addItem(name, name)
        self.pos_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.pos_combo)

        ll.addWidget(QLabel("前景尺寸"))
        self.scale_combo = QComboBox()
        for name in _SCALES:
            self.scale_combo.addItem(name, name)
        self.scale_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.scale_combo)

        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无素材", "选择底图与前景图后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._base = None
        self._fg = None
        self._result = None
        self.base_path = ""
        self.fg_path = ""

    def _open(self, which):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        try:
            with Image.open(path) as original:
                im = ImageOps.exif_transpose(original).convert("RGBA")
            if which == "base":
                self._base, self.base_path = im, path
            else:
                self._fg, self.fg_path = im, path
        except Exception as error:
            QMessageBox.warning(self, "打开失败", describe(error))
            return
        self._reflow()

    def _reflow(self):
        if self._base is None or self._fg is None:
            return
        bw, bh = self._base.size
        scale_name = self.scale_combo.currentData()
        if scale_name == "半幅":
            scale = (bw // 2, bh // 2)
        elif scale_name == "铺满":
            scale = (bw, bh)
        else:
            scale = None

        fg = self._fg
        if scale:
            fg = fg.resize(scale, Image.Resampling.LANCZOS)
        fw, fh = fg.size

        pos_name = self.pos_combo.currentData()
        if pos_name == "居中":
            position = ((bw - fw) // 2, (bh - fh) // 2)
        elif pos_name == "右下":
            position = (bw - fw, bh - fh)
        else:
            position = (0, 0)

        self._result = blend_layers(
            self._base, fg, mode=self.mode_combo.currentData(),
            opacity=self.opacity_combo.currentData(), position=position,
            scale=scale)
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
            QMessageBox.warning(self, "导出失败", "请先选择底图与前景图。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.base_path))[0] or "blend"
        path = unique_path(os.path.join(out_dir, f"{stem}_blend.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出混合图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "图层混合", path)
            QMessageBox.information(self, "导出完成", "混合图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
