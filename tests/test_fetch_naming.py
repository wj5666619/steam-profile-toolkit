"""获取背景按 AppID 命名的测试。

用法: python -m pytest tests/test_fetch_naming.py -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.common.paths import unique_path
from wj5666619.services.fetch.urls import appid_from_url


def test_appid_from_fastly_links():
    assert appid_from_url(
        "https://shared.fastly.steamstatic.com/community_assets/images/items/"
        "323490/73a36f9f6cc502f2a07ba3ad4bb2c6dc3c09620b.jpg") == "323490"
    assert appid_from_url(
        "https://shared.fastly.steamstatic.com/community_assets/images/items/"
        "2351090/75435e9cbc718b2edeec23c1b008f81a2dca013e.webm") == "2351090"


def test_appid_from_steam_design_links():
    assert appid_from_url(
        "https://steam.design/#https://steamcdn-a.akamaihd.net/"
        "steamcommunity/public/images/items/342650/"
        "febf9c24dc30a818e4fcf4caf66ffec1264e40b3.jpg") == "342650"
    # 大写扩展名同样识别
    assert appid_from_url(
        "https://steam.design/#https://steamcdn-a.akamaihd.net/"
        "steamcommunity/public/images/items/312780/"
        "c507cfc3978e04ff624b1b979c79a9c9ed4469b9.JPG") == "312780"


def test_non_item_link_has_no_appid():
    assert appid_from_url("https://p1.music.126.net/abc/cover.jpg") == ""


def test_same_appid_does_not_overwrite(tmp_path):
    os.makedirs(tmp_path, exist_ok=True)
    first = tmp_path / "323490.jpg"
    first.touch()
    assert unique_path(first) == str(tmp_path / "323490_1.jpg")
