"""预设文字模板管理。

不负责：不碰上传。
调用方：app.shell"""

from PySide6.QtCore import QTimer
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import QDialog
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QPlainTextEdit
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QScrollArea
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.common.json_store import load_text_templates
from wj5666619.common.json_store import save_text_templates



class TextTemplateDialog(QDialog):
    """预设文字模板管理：卡片纯展示，右上角删除、右下角复制；底部固定添加区。

    非模态，复制后可直接切回主窗口粘贴。数据存 data/template/text template.json。
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("预设模板")
        # 显式保留「关闭按钮」：之前用「去掉帮助按钮」的写法，Windows 下标题栏
        # 虽然画出 X，点击却不触发 close()，只能靠 ESC。这里明确声明需要的标志。
        self.setWindowFlags(
            Qt.Dialog | Qt.WindowTitleHint | Qt.WindowSystemMenuHint | Qt.WindowCloseButtonHint)
        self.resize(520, 520)
        self.setMinimumSize(360, 360)
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        tip = QLabel("点击卡片右下角【复制】把文字放到剪贴板，右上角 ✕ 删除该条。")
        tip.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        tip.setWordWrap(True)
        root.addWidget(tip)

        # ---- 上方可滚动的预设卡片列表 ----
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.StyledPanel)
        self.cards_host = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_host)
        self.cards_layout.setContentsMargins(8, 8, 8, 8)
        self.cards_layout.setSpacing(8)
        self.cards_layout.addStretch(1)
        self.scroll.setWidget(self.cards_host)
        root.addWidget(self.scroll, 1)

        # ---- 底部固定：输入框 + 添加按钮 ----
        add_row = QVBoxLayout()
        self.add_edit = QPlainTextEdit()
        self.add_edit.setPlaceholderText("输入要保存的预设文字（可多行）…")
        self.add_edit.setFixedHeight(92)
        add_row.addWidget(self.add_edit)
        add_btn_row = QHBoxLayout()
        add_btn_row.addStretch(1)
        self.btn_add = QPushButton("添加预设")
        self.btn_add.setStyleSheet(
            "QPushButton { padding:6px 16px; background:#1f7a4d; color:white; "
            "border:1px solid #185f3b; }")
        self.btn_add.clicked.connect(self.add_template)
        add_btn_row.addWidget(self.btn_add)
        add_row.addLayout(add_btn_row)
        root.addLayout(add_row)

        self.items = load_text_templates()
        self._render_cards()

    def _render_cards(self):
        """按当前 items 重绘所有卡片。"""
        while self.cards_layout.count() > 1:
            it = self.cards_layout.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
            it.layout() and it.layout().deleteLater()
        for idx, text in enumerate(self.items):
            card = QFrame()
            card.setFrameShape(QFrame.StyledPanel)
            card.setStyleSheet(
                "QFrame { background:#111820; border:1px solid #365264; border-radius:4px; }")
            v = QVBoxLayout(card)
            v.setContentsMargins(10, 8, 10, 8)
            v.setSpacing(4)

            top = QHBoxLayout()
            top.addStretch(1)
            btn_del = QPushButton("✕")
            btn_del.setFixedSize(22, 22)
            btn_del.setToolTip("删除这条预设")
            btn_del.setStyleSheet(
                "QPushButton { color:#c9d1d9; background:#2b3038; border:1px solid #555; }")
            btn_del.clicked.connect(lambda _=False, i=idx: self.remove_template(i))
            top.addWidget(btn_del)
            v.addLayout(top)

            body = QLabel(text)
            body.setTextInteractionFlags(Qt.TextSelectableByMouse)
            body.setWordWrap(True)
            body.setStyleSheet("color:#e6edf3; font-size:10pt;")
            v.addWidget(body, 1)

            bottom = QHBoxLayout()
            bottom.addStretch(1)
            btn_copy = QPushButton("复制")
            btn_copy.setFixedWidth(56)
            btn_copy.setToolTip("复制这条预设文字到剪贴板")
            btn_copy.setStyleSheet(
                "QPushButton { padding:4px 8px; background:#b8860b; color:white; "
                "border:1px solid #8b6508; }")
            btn_copy.clicked.connect(
                lambda _=False, t=text, b=btn_copy: self.copy_template(t, b))
            bottom.addWidget(btn_copy)
            v.addLayout(bottom)

            self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)

    def _persist(self):
        if not save_text_templates(self.items):
            QMessageBox.warning(self, "保存失败", "预设写入文件失败，请检查 exe 目录权限。")

    def add_template(self):
        text = self.add_edit.toPlainText().strip()
        if not text:
            QMessageBox.information(self, "空内容", "请先输入预设文字。")
            return
        self.items.append(text)
        self.add_edit.clear()
        self._persist()
        self._render_cards()

    def remove_template(self, index):
        """删除前弹出确认，防止误删。"""
        if not (0 <= index < len(self.items)):
            return
        reply = QMessageBox.question(
            self, "删除预设", "要删除这条文字预设吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        del self.items[index]
        self._persist()
        self._render_cards()

    def copy_template(self, text, btn=None):
        """复制到剪贴板，并给按钮一段按下去的反馈动画（短时变绿+文字变「已复制」）。"""
        QApplication.clipboard().setText(text)
        if btn is None:
            return
        normal = ("QPushButton { padding:4px 8px; background:#b8860b; color:white; "
                  "border:1px solid #8b6508; }")
        active = ("QPushButton { padding:3px 6px 5px 10px; background:#2ea44f; color:white; "
                  "border:1px solid #1c7a34; }")   # 下压：上边距小、下边距大
        btn.setText("已复制")
        btn.setStyleSheet(active)
        QTimer.singleShot(900, lambda: self._restore_copy_btn(btn, normal))

    def _restore_copy_btn(self, btn, normal_style):
        """动画结束恢复按钮原样（卡片可能已被重绘删除，容错处理）。"""
        try:
            btn.setText("复制")
            btn.setStyleSheet(normal_style)
        except RuntimeError:
            pass
