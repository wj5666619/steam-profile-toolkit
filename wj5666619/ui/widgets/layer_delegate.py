"""图层列表行委托。

不负责：不管数据。
调用方：ui.pages.crop_page"""

from PySide6.QtCore import QLineF
from PySide6.QtGui import QColor
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QStyledItemDelegate
from wj5666619.ui.theme.apply import theme_color



# ---------------------------------------------------------------- 主窗口 ----
class LayerItemDelegate(QStyledItemDelegate):
    """图层框每行的委托：右侧画一个 ✕ 删除按钮；点击其余区域仍可选中/拖动排序。

    用委托而不是在 item 里塞 QWidget，是为了不破坏 QListWidget 的
    InternalMove 拖动排序（itemWidget 会吞掉拖动事件）。
    """
    CLOSE_W = 26                  # 行尾留给 ✕ 的宽度（点击热区略大，好点）

    def __init__(self, parent=None):
        super().__init__(parent)
        self.hover_row = -1       # 当前鼠标悬停在 ✕ 上的行，用于高亮反馈

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        r = option.rect
        cx = r.right() - self.CLOSE_W / 2 - 4
        cy = r.center().y()
        d = 4
        hovered = (index.row() == self.hover_row)
        painter.save()
        painter.setPen(QPen(QColor(theme_color("danger", "#ff5c5c" if hovered else "#ff8a8a")),
                            2 if hovered else 1))
        painter.drawLine(QLineF(cx - d, cy - d, cx + d, cy + d))
        painter.drawLine(QLineF(cx + d, cy - d, cx - d, cy + d))
        painter.restore()

    def close_hit(self, pos, rect):
        """viewport 坐标点是否落在某行的 ✕ 热区内。"""
        return (rect.right() - self.CLOSE_W - 2 <= pos.x() <= rect.right() + 2
                and rect.top() <= pos.y() <= rect.bottom())
