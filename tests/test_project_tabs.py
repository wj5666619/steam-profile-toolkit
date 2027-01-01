"""多工程注册表单测：创建 / 复用 / 新建 / 关闭回退 / 标题序号，用桩编辑器隔离真实 Qt 画布。"""

import pytest
from PySide6.QtWidgets import (
    QApplication,
    QPushButton,
    QStackedWidget,
    QTabBar,
    QWidget,
)

from wj5666619.media.image.template import GUIDE
from wj5666619.ui.pages import guide_page as gp


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def _make_editor(back, cutout, kind=None, open_kind=None, draft_key=None):
    w = QWidget()
    w.kind = kind
    w.draft_key = draft_key or kind
    w.dirty = False
    w.job = None
    w.stop = lambda: None
    w.save_draft = lambda: None
    w.clear_draft = lambda: None
    w.has_draft = lambda: False
    w.restore_draft = lambda: False
    w.apply_shortcuts = lambda: None
    return w


@pytest.fixture
def host(app, monkeypatch):
    monkeypatch.setattr(gp, "TemplateEditor", _make_editor)
    h = gp.GuidePageMixin()
    h.studio_stack = QStackedWidget()
    h.studio_tabs = QTabBar()
    h.studio_tab_bar = QWidget()
    h.studio_new_btn = QPushButton("+")
    h.projects = []
    h.editors = {}
    h.open_studio = lambda: None
    h.studio_cutout = lambda: None
    return h


def test_open_editor_reuses_default_project(host):
    host.open_editor(GUIDE)
    assert len(host.projects) == 1
    first = host.editors[GUIDE]
    host.open_editor(GUIDE)
    assert len(host.projects) == 1
    assert host.editors[GUIDE] is first
    assert host.all_editors() == [first]


def test_new_project_isolated_draft(host):
    host.open_editor(GUIDE)
    host.new_project()
    assert len(host.projects) == 2
    second = host.projects[1]["editor"]
    assert second.draft_key != GUIDE
    assert "__" in second.draft_key
    assert len(host.all_editors()) == 2


def test_close_project_falls_back_to_remaining(host):
    host.open_editor(GUIDE)
    host.new_project()
    remaining = host.projects[1]["editor"]
    host.close_project(0)
    assert len(host.projects) == 1
    assert host.editors[GUIDE] is remaining
    assert host.projects[0]["editor"] is remaining


def test_close_last_project_goes_home(host):
    home = []
    host.open_studio = lambda: home.append("home")
    host.open_editor(GUIDE)
    host.close_project(0)
    assert host.projects == []
    assert host.editors == {}
    assert home == ["home"]


def test_title_numbering_when_same_kind(host):
    host.open_editor(GUIDE)
    host.new_project()
    titles = [host.studio_tabs.tabText(i) for i in range(host.studio_tabs.count())]
    assert titles[0] == f"{GUIDE} 1"
    assert titles[1] == f"{GUIDE} 2"
