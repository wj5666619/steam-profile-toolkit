"""i18n 翻译层单测：语言偏好读写、取词兜底、非法值回退。"""

import pytest

from wj5666619.common import i18n


@pytest.fixture
def isolated_prefs(monkeypatch, tmp_path):
    """把 settings.json 重定向到临时目录，避免污染真实偏好。"""
    monkeypatch.setattr(
        "wj5666619.common.preference.settings_path",
        lambda: str(tmp_path / "settings.json"),
    )
    return tmp_path


def test_default_lang_is_zh(isolated_prefs):
    assert i18n.current_lang() == i18n.LANG_ZH
    assert i18n.t("tab.studio") == "作图坊"


def test_set_lang_en_switch(isolated_prefs):
    i18n.set_lang("en")
    assert i18n.current_lang() == "en"
    assert i18n.t("tab.studio") == "Studio"
    assert i18n.t("set.theme") == "Theme"


def test_invalid_lang_falls_back_to_zh(isolated_prefs):
    i18n.set_lang("fr")
    assert i18n.current_lang() == i18n.LANG_ZH


def test_missing_key_returns_key(isolated_prefs):
    assert i18n.t("no.such.key") == "no.such.key"


def test_lang_names_cover_all_langs():
    assert set(i18n.LANG_NAMES) == set(i18n.LANGS)


def test_every_key_has_english_translation():
    zh_keys = set(i18n._STRINGS[i18n.LANG_ZH])
    en_keys = set(i18n._STRINGS[i18n.LANG_EN])
    assert zh_keys == en_keys


def test_settings_lang_switches_nav_ui(isolated_prefs):
    from PySide6.QtWidgets import QApplication
    from wj5666619.app.shell import MainWindow
    from wj5666619.ui.dialogs.settings import SettingsDialog

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    dlg = SettingsDialog(win)

    assert win.btn_studio_tab.text() == "作图坊"

    dlg.lang_combo.setCurrentIndex(dlg.lang_combo.findData("en"))
    assert i18n.current_lang() == "en"
    # 主窗口导航与设置导航都即时刷新为英文
    assert win.btn_studio_tab.text() == "Studio"
    assert dlg.nav.item(0).text() == "Theme"

    dlg.lang_combo.setCurrentIndex(dlg.lang_combo.findData("zh"))
    assert win.btn_studio_tab.text() == "作图坊"

