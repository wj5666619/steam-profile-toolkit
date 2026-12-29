"""批量图片转换：多选静态图 → 统一改长边 / 转格式 / 调质量 → 导出到目录。

纯 UI 接线；转换在 media.image.convert。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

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
from wj5666619.media.image.convert import convert_image
from wj5666619.ui.paths import saved_output_dir, remember_output_dir


_EXTS = {"png": ".png", "jpg": ".jpg", "webp": ".webp"}
_FORMATS = (("PNG", "png"), ("JPEG", "jpg"), ("WebP", "webp"))
_LONGEST = (("不限", 0), ("512 px", 512), ("1024 px", 1024),
            ("1280 px", 1280), ("1920 px", 1920))
_QUALITY = (("高", 95), ("较高", 90), ("标准", 80), ("压缩", 60))


class BatchConvertToolWidget(QWidget):
    """批量改尺寸/格式：添加图片 → 选目标格式与长边 → 批量导出。"""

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
        self.btn_clear = QPushButton("清空列表")
        self.btn_clear.clicked.connect(self._clear)
        ll.addWidget(self.btn_clear)
        root.addWidget(left, 2)

        right = QGroupBox("导出设置")
        rl = QVBoxLayout(right)

        rl.addWidget(QLabel("输出格式"))
        self.format_combo = QComboBox()
        for name, key in _FORMATS:
            self.format_combo.addItem(name, key)
        rl.addWidget(self.format_combo)

        rl.addWidget(QLabel("长边尺寸"))
        self.longest_combo = QComboBox()
        for name, val in _LONGEST:
            self.longest_combo.addItem(name, val)
        rl.addWidget(self.longest_combo)

        rl.addWidget(QLabel("质量"))
        self.quality_combo = QComboBox()
        for name, val in _QUALITY:
            self.quality_combo.addItem(name, val)
        rl.addWidget(self.quality_combo)

        self.btn_export = QPushButton("批量导出")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        rl.addWidget(self.btn_export)
        rl.addStretch(1)
        root.addWidget(right, 1)

        self._files: list[str] = []

    def _add(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "添加图片", "",
            "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        for path in paths:
            if path not in self._files:
                self._files.append(path)
                self.list.addItem(os.path.basename(path))

    def _clear(self):
        self._files.clear()
        self.list.clear()

    def _export(self):
        if not self._files:
            QMessageBox.warning(self, "导出失败", "请先添加要处理的图片。")
            return
        out_dir = QFileDialog.getExistingDirectory(self, "选择输出目录", saved_output_dir())
        if not out_dir:
            return
        fmt = self.format_combo.currentData()
        longest = self.longest_combo.currentData()
        quality = self.quality_combo.currentData()
        ext = _EXTS[fmt]

        ok, failed = 0, []
        for src in self._files:
            stem = os.path.splitext(os.path.basename(src))[0] or "image"
            dest = os.path.join(out_dir, f"{stem}_conv{ext}")
            try:
                convert_image(src, dest, fmt=fmt, longest=longest, quality=quality)
                ok += 1
                from wj5666619.common import export_history
                export_history.record(fmt.upper(), "批量转换", dest)
            except Exception as error:
                failed.append(f"{os.path.basename(src)}：{describe(error)}")
        remember_output_dir(out_dir)

        if failed:
            QMessageBox.warning(
                self, "导出完成（部分失败）",
                f"成功 {ok} 张；失败 {len(failed)} 张：\n" + "\n".join(failed[:8]))
        else:
            QMessageBox.information(
                self, "导出完成", f"已成功导出 {ok} 张图片到：\n{out_dir}")
