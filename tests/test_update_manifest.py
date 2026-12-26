"""更新多源候选的性质测试：直连优先、镜像不重复套、非 GitHub 不加速。

用法: python -m pytest tests/test_update_manifest.py -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.updater.manifest import MIRROR_PREFIXES, candidate_urls
from wj5666619.updater.manifest import check_candidate_urls, RAW_MAIN_CHECK_URL
from wj5666619.updater.manifest import source_url, update_sources


def test_github_url_direct_first():
    url = "https://github.com/owner/repo/releases/latest/download/version.json"
    urls = candidate_urls(url)
    assert urls[0] == url                      # 直连排第一
    assert len(urls) == 1 + len(MIRROR_PREFIXES)
    # 后续每条都是某个镜像前缀 + 原直链
    for prefix, candidate in zip(MIRROR_PREFIXES, urls[1:]):
        assert candidate.startswith(prefix)
        assert candidate[len(prefix):] == url


def test_mirror_prefix_not_duplicated():
    for prefix in MIRROR_PREFIXES:
        url = prefix + "https://github.com/owner/repo/x.exe"
        urls = candidate_urls(url)
        assert urls == [url]                   # 已带前缀，不重复拼接


def test_non_github_url_not_proxied():
    url = "https://gitee.com/owner/repo/releases/download/v1.1/app.exe"
    assert candidate_urls(url) == [url]


def test_invalid_url_empty():
    assert candidate_urls("") == []
    assert candidate_urls("ftp://example.com/x") == []
    assert candidate_urls("not-a-url") == []


def test_raw_github_host_also_proxied():
    url = "https://raw.githubusercontent.com/owner/repo/main/version.json"
    urls = candidate_urls(url)
    assert urls[0] == url
    assert len(urls) == 1 + len(MIRROR_PREFIXES)


def test_update_sources_both_ordered():
    info = {
        "download_url": "https://site.example.com/app.exe",
        "github_download_url": "https://github.com/owner/repo/releases/download/v1/app.exe",
    }
    assert update_sources(info) == [("site", info["download_url"]),
                                     ("github", info["github_download_url"])]
    assert source_url(info, "site") == info["download_url"]
    assert source_url(info, "github") == info["github_download_url"]


def test_update_sources_single_source():
    info = {"download_url": "https://site.example.com/app.exe"}
    assert update_sources(info) == [("site", info["download_url"])]
    assert source_url(info, "github") == ""


def test_update_sources_filter_invalid():
    info = {
        "download_url": "ftp://example.com/app.exe",
        "github_download_url": "  ",
        "notes": "not a url",
    }
    assert update_sources(info) == []
    assert source_url({}, "site") == ""


def test_update_sources_empty():
    assert update_sources(None) == []
    assert update_sources({}) == []


def test_check_candidates_primary_then_fallback():
    url = "https://github.com/owner/repo/releases/latest/download/version.json"
    urls = check_candidate_urls(url)
    primary = candidate_urls(url)
    fallback = candidate_urls(RAW_MAIN_CHECK_URL)
    assert urls[:len(primary)] == primary          # 配置源在前
    assert urls[len(primary):] == fallback         # main raw 兜底在后
    assert len(urls) == len(set(urls))            # 去重


def test_check_candidates_invalid_primary_only_fallback():
    urls = check_candidate_urls("")
    assert urls == candidate_urls(RAW_MAIN_CHECK_URL)
    urls = check_candidate_urls("ftp://example.com/x")
    assert urls == candidate_urls(RAW_MAIN_CHECK_URL)
