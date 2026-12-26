"""下载回退候选顺序与去重的离线测试（不真实联网，替身 _download_one）。

用法: python -m pytest tests/test_update_fallback.py -q
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtWidgets import QApplication

from wj5666619.jobs.update_jobs import UpdateDownloadWorker
from wj5666619.updater.manifest import candidate_urls

app = QApplication.instance() or QApplication([])


def test_fallback_order_main_then_secondary():
    main = "https://github.com/owner/repo/releases/download/v1/app.exe"
    secondary = "https://site.example.com/app.exe"
    worker = UpdateDownloadWorker(main, fallback_url=secondary)
    tried = []

    def fake_one(url, dest, md5, lo, hi, label, sha=""):
        tried.append(url)
        raise RuntimeError("boom")

    worker._download_one = fake_one
    with pytest.raises(RuntimeError):
        worker._download_with_fallback([main, secondary], "dest.exe", "", 0, 100, "x")

    expected = candidate_urls(main) + candidate_urls(secondary)
    assert tried == expected
    # 主源候选在前，次源候选在后
    assert tried[:len(candidate_urls(main))] == candidate_urls(main)
    assert tried[len(candidate_urls(main)):] == candidate_urls(secondary)


def test_fallback_candidates_deduped():
    main = "https://github.com/owner/repo/releases/download/v1/app.exe"
    worker = UpdateDownloadWorker(main, fallback_url=main)  # 主次同源
    tried = []

    def fake_one(url, dest, md5, lo, hi, label, sha=""):
        tried.append(url)
        raise RuntimeError("boom")

    worker._download_one = fake_one
    with pytest.raises(RuntimeError):
        worker._download_with_fallback([main, main], "dest.exe", "", 0, 100, "x")

    assert tried == candidate_urls(main)
    assert len(tried) == len(set(tried))


def test_fallback_no_valid_url():
    worker = UpdateDownloadWorker("")
    worker._download_one = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    with pytest.raises(RuntimeError, match="有效的 http/https"):
        worker._download_with_fallback([], "dest.exe", "", 0, 100, "x")


def test_choose_update_no_source_returns_none():
    from wj5666619.ui.dialogs.update_source import choose_update
    assert choose_update(None, {}) is None
    assert choose_update(None, None) is None


def test_choose_update_single_source_returns_label():
    from wj5666619.ui.dialogs.update_source import choose_update
    info = {"download_url": "https://site.example.com/app.exe"}
    assert choose_update(None, info) == "site"
    info = {"github_download_url": "https://github.com/owner/repo/x.exe"}
    assert choose_update(None, info) == "github"
