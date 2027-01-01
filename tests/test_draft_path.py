"""草稿路径隔离单测：不同工程 key 落到不同草稿文件，特殊字符归一化。"""

import os

from wj5666619.ui import paths


def _patch_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "template_draft_dir", lambda: str(tmp_path))


def test_distinct_keys_yield_distinct_files(monkeypatch, tmp_path):
    _patch_dir(monkeypatch, tmp_path)
    p1 = paths.template_draft_path("guide")
    p2 = paths.template_draft_path("guide__9f3c1a")
    assert p1 != p2
    assert os.path.basename(p1) == "guide.neko"
    assert os.path.basename(p2) == "guide__9f3c1a.neko"


def test_special_chars_are_stripped(monkeypatch, tmp_path):
    _patch_dir(monkeypatch, tmp_path)
    p = paths.template_draft_path("Art 精选!@#")
    assert os.path.basename(p) == "art.neko"


def test_empty_key_falls_back_to_guide(monkeypatch, tmp_path):
    _patch_dir(monkeypatch, tmp_path)
    assert os.path.basename(paths.template_draft_path("")) == "guide.neko"
    assert os.path.basename(paths.template_draft_path(None)) == "guide.neko"
