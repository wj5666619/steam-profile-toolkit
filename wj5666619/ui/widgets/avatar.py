"""正圆头像加载：优先本机缓存的官网社区头像，缺失回退内置 / 外置品牌图。

不负责：不决定在哪显示、不画外框。调用方拿不到位图时自行给文字/字符兜底。
"""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPainter, QPainterPath, QPixmap

from wj5666619.common.paths import bundled_resource, resource_path
from wj5666619.services.community.client import cached_avatar_file


def _candidate_sources():
    """品牌兜底图候选路径：内置随 exe 的高清 png 优先，外置 data/resource 兜底。"""
    for rel in ("data/resource/app.png", "data/resource/app.ico"):
        p = bundled_resource(rel)
        if p and os.path.isfile(p):
            yield p
    for rel in ("data/resource/app.png", "data/resource/app.ico"):
        p = resource_path(rel)
        if os.path.isfile(p):
            yield p


def _load_source():
    """按顺序找可用的头像源图；都缺失返回 None。"""
    cached = cached_avatar_file()
    if cached:
        pm = QPixmap(cached)
        if not pm.isNull():
            return pm
    for p in _candidate_sources():
        pm = QPixmap(p)
        if not pm.isNull():
            return pm
    return None


def avatar_pixmap(side=38):
    """返回裁好的正圆 QPixmap；资源缺失返回 None。"""
    src = _load_source()
    if src is None:
        return None
    pm = src.scaled(side, side, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    canvas = QPixmap(side, side)
    canvas.fill(Qt.transparent)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing, True)
    circle = QPainterPath()
    circle.addEllipse(0, 0, side, side)
    painter.setClipPath(circle)
    painter.drawPixmap((side - pm.width()) // 2, (side - pm.height()) // 2, pm)
    painter.end()
    return canvas


def avatar_icon(side=38):
    """头像按钮用的 QIcon；资源缺失返回 None。"""
    pm = avatar_pixmap(side)
    return QIcon(pm) if pm is not None else None
