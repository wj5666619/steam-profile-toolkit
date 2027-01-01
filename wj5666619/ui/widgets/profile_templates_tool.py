"""主页文案模板工具：About me 模板填表、信息框边框，一键复制纯文本。

模板与边框在 common.profile_templates；这里只搭界面与剪贴板交互。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common import profile_templates
from wj5666619.common.profile_templates import GUIDE_COVER_PRESETS
from wj5666619.media.image.text_showcase import render_cover_card


class ProfileTemplateToolWidget(QWidget):
    """选择简介模板 → 填字段 → 生成可复制文案；附信息框边框。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        # ---------- About me 模板 ----------
        about = QGroupBox("主页简介模板")
        al = QVBoxLayout(about)

        self.template_combo = QComboBox()
        for _id, label, fields in profile_templates.about_templates():
            self.template_combo.addItem(label, _id)
        self.template_combo.currentIndexChanged.connect(self._rebuild_fields)
        al.addWidget(self.template_combo)

        self.field_box = QVBoxLayout()
        al.addLayout(self.field_box)
        self._field_edits = {}

        self.about_preview = QPlainTextEdit()
        self.about_preview.setReadOnly(True)
        self.about_preview.setMinimumHeight(120)
        al.addWidget(self.about_preview)

        row = QHBoxLayout()
        self.btn_copy_about = QPushButton("复制简介")
        self.btn_copy_about.setProperty("role", "primary")
        self.btn_copy_about.clicked.connect(self._copy_about)
        row.addWidget(self.btn_copy_about)
        row.addStretch(1)
        al.addLayout(row)
        root.addWidget(about, 1)

        # ---------- 信息框边框 ----------
        box = QGroupBox("信息框边框")
        bl = QVBoxLayout(box)
        head = QHBoxLayout()
        head.addWidget(QLabel("边框"))
        self.box_combo = QComboBox()
        for key, label in profile_templates.BOX_STYLES:
            self.box_combo.addItem(label, key)
        self.box_combo.currentIndexChanged.connect(self._render_box)
        head.addWidget(self.box_combo)
        head.addStretch(1)
        bl.addLayout(head)

        self.box_body = QPlainTextEdit()
        self.box_body.setPlaceholderText("每行一条信息，例如：\n阿伟\n在线 · 收集成就")
        self.box_body.setMinimumHeight(90)
        self.box_body.textChanged.connect(self._render_box)
        bl.addWidget(self.box_body)

        self.box_preview = QPlainTextEdit()
        self.box_preview.setReadOnly(True)
        self.box_preview.setMinimumHeight(110)
        bl.addWidget(self.box_preview)

        brow = QHBoxLayout()
        self.btn_copy_box = QPushButton("复制信息框")
        self.btn_copy_box.setProperty("role", "primary")
        self.btn_copy_box.clicked.connect(self._copy_box)
        brow.addWidget(self.btn_copy_box)
        brow.addStretch(1)
        bl.addLayout(brow)
        root.addWidget(box, 1)

        # ---------- 指南封面预设 ----------
        cover = QGroupBox("指南封面预设")
        cv = QVBoxLayout(cover)
        self.cover_combo = QComboBox()
        for preset in GUIDE_COVER_PRESETS:
            self.cover_combo.addItem(preset["label"], preset["id"])
        self.cover_combo.currentIndexChanged.connect(self._render_cover)
        cv.addWidget(self.cover_combo)
        self.cover_preview = QLabel()
        self.cover_preview.setAlignment(Qt.AlignCenter)
        self.cover_preview.setMinimumHeight(150)
        cv.addWidget(self.cover_preview)
        root.addWidget(cover, 1)

        self._rebuild_fields()
        self._render_box()
        self._render_cover()

    def _render_cover(self):
        im = render_cover_card(self.cover_combo.currentData(), (600, 260))
        qimg = QImage(im.tobytes(), im.width, im.height,
                      im.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.cover_preview.setPixmap(pix)

    def _rebuild_fields(self):
        # 清掉旧字段行
        while self.field_box.count():
            item = self.field_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._field_edits = {}
        template_id = self.template_combo.currentData()
        _id, _label, fields = next(
            (t for t in profile_templates.about_templates() if t[0] == template_id),
            ("", "", []))
        for key, label, placeholder in fields:
            edit = QLineEdit()
            edit.setPlaceholderText(placeholder)
            edit.textChanged.connect(self._render_about)
            self.field_box.addWidget(QLabel(label))
            self.field_box.addWidget(edit)
            self._field_edits[key] = edit
        self._render_about()

    def _render_about(self):
        template_id = self.template_combo.currentData()
        fields = {k: e.text() for k, e in self._field_edits.items()}
        text = profile_templates.render_about(template_id, fields)
        self.about_preview.setPlainText(text)

    def _render_box(self):
        lines = self.box_body.toPlainText().splitlines()
        style = self.box_combo.currentData()
        self.box_preview.setPlainText(profile_templates.render_info_box(style, lines))

    def _copy_about(self):
        QApplication.clipboard().setText(self.about_preview.toPlainText())
        self.btn_copy_about.setText("已复制 ✓")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1200, lambda: self.btn_copy_about.setText("复制简介"))

    def _copy_box(self):
        QApplication.clipboard().setText(self.box_preview.toPlainText())
        self.btn_copy_box.setText("已复制 ✓")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1200, lambda: self.btn_copy_box.setText("复制信息框"))
