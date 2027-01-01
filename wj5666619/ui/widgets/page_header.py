"""统一页头：主标题 + 一句副标题。

各模块页面顶部统一用这一组，避免有的页直接摊卡片、有的页标题散落各处。
标题 / 副标题的字号、字重、颜色交给全局 QSS 的 ``#pageTitle`` / ``#pageSubtitle``，
这里只负责结构与间距，不写死颜色（跟随主题）。
"""

from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget


def make_page_header(title, subtitle=""):
    """返回页头容器：主标题在上，可选副标题在下。

    title: 页面主标题（建议走 i18n 取导航同名文案）。
    subtitle: 一句次级说明，留空则只显示标题。
    """
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(3)

    title_lab = QLabel(title)
    title_lab.setObjectName("pageTitle")
    lay.addWidget(title_lab)

    if subtitle:
        sub_lab = QLabel(subtitle)
        sub_lab.setObjectName("pageSubtitle")
        sub_lab.setWordWrap(True)
        lay.addWidget(sub_lab)

    return box
