"""图标多尺寸打包工具：一张图导出多尺寸 PNG 并打成 ZIP，纯 UI 接线。

打包在 media.image.icon_pack；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.icon_pack import (
    AVATAR_SIZES,
    ICON_SIZES,
    pack_icons,
    render_icon,
)
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


class IconPackToolWidget(QWidget):
    """选图 → 选规格（图标 / 头像）→ 勾选导出尺寸 → 打包 ZIP。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._source = None
        self.src_path = ""
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("导出尺寸")
        ll = QVBoxLayout(left)
        self.spec = QComboBox()
        self.spec.addItem("图标（全套）", "icon")
        self.spec.addItem("头像（Steam 规格）", "avatar")
        self.spec.currentIndexChanged.connect(self._rebuild_sizes)
        ll.addWidget(self.spec)
        self.size_box_host = QVBoxLayout()
        ll.addLayout(self.size_box_host)
        self.size_checks: list[QCheckBox] = []
        self._rebuild_sizes()

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        self.btn_export = QPushButton("打包 ZIP")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览（最大尺寸）")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无图片", "选择或拖入图片后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

    def _current_sizes(self):
        return AVATAR_SIZES if self.spec.currentData() == "avatar" else ICON_SIZES

    def _rebuild_sizes(self):
        while self.size_box_host.count():
            item = self.size_box_host.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self.size_checks = []
        for size in self._current_sizes():
            box = QCheckBox(f"{size} × {size}")
            box.setChecked(True)
            box.stateChanged.connect(self._show_preview)
            self.size_checks.append(box)
            self.size_box_host.addWidget(box)
        self._show_preview()

    def _selected_sizes(self):
        return [int(self.size_checks[i].text().split()[0])
                for i, box in enumerate(self.size_checks) if box.isChecked()]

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
        self._show_preview()

    def _show_preview(self):
        if self._source is None:
            return
        sizes = self._selected_sizes() or list(self._current_sizes())
        img = render_icon(self._source, max(sizes))
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._source is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        sizes = self._selected_sizes()
        if not sizes:
            QMessageBox.warning(self, "导出失败", "至少勾选一个导出尺寸。")
            return
        out_dir = saved_output_dir()
        prefix = self.spec.currentData()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "avatar"
        suffix = "avatars" if prefix == "avatar" else "icons"
        path = unique_path(os.path.join(out_dir, f"{stem}_{suffix}.zip"))
        path, _ = QFileDialog.getSaveFileName(self, "打包 ZIP", path, "ZIP (*.zip)")
        if not path:
            return
        try:
            pack_icons(self._source, path, sizes=sizes, prefix=prefix)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            label = "头像多规格打包" if prefix == "avatar" else "图标多尺寸打包"
            export_history.record("ZIP", label, path)
            QMessageBox.information(self, "导出完成", f"{label} ZIP 已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
