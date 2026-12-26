"""net.describe() 异常分类离线测试：网络/文件/超时/SSL 各分支与回退。"""
import os
import ssl
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.common import net
from wj5666619.common.net import describe


def test_refused_classified():
    msg = describe(ConnectionRefusedError(10061, "拒绝"))
    assert "连接被拒" in msg


def test_timeout_classified():
    msg = describe(TimeoutError("timed out"))
    assert "超时" in msg


def test_missing_file_classified():
    msg = describe(FileNotFoundError(2, "找不到文件"))
    assert "找不到程序或文件" in msg


def test_ssl_handshake_classified():
    msg = describe(ssl.SSLError("SSLV3_ALERT_HANDSHAKE_FAILURE"))
    assert "握手失败" in msg


def test_unknown_falls_back_to_str():
    err = ValueError("这里是业务文案")
    assert describe(err) == "这里是业务文案"


def test_browser_proxy_empty(monkeypatch):
    monkeypatch.setattr(net, "proxies", lambda: {})
    assert net.browser_proxy_server() == ""


def test_browser_proxy_prefers_https(monkeypatch):
    monkeypatch.setattr(net, "proxies",
                        lambda: {"http": "127.0.0.1:7890", "https": "127.0.0.1:7891"})
    assert net.browser_proxy_server() == "http://127.0.0.1:7891"


def test_browser_proxy_falls_back_http(monkeypatch):
    monkeypatch.setattr(net, "proxies", lambda: {"http": "127.0.0.1:7890"})
    assert net.browser_proxy_server() == "http://127.0.0.1:7890"


def test_browser_proxy_keeps_socks5(monkeypatch):
    monkeypatch.setattr(net, "proxies",
                        lambda: {"https": "socks5://127.0.0.1:10808"})
    assert net.browser_proxy_server() == "socks5://127.0.0.1:10808"
