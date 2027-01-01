"""Steam 主页展柜（showcase）类型枚举与提交参数构造。

真机抓包确认（2026-12-26，账号 EN54188）：
- 落库端点 ``<g_rgProfileData.url>ajaxsetshowcaseconfig``，POST 表单；
- 字段 ``appid / publishedfileid / customization_type / purchaseid / slot / sessionid``；
- 成功响应 ``{"result": 1}``。

作品类（publishedfileid）与游戏类（appid）走同一端点，params 按类型透传。
本模块只做纯数据构造与解析，不发请求、不碰 Qt；浏览器端 manager.js 复用同一套字段名。
"""

from __future__ import annotations

import json
from typing import Any, Mapping

# ---- 展柜类型（customization_type）----
SHOWCASE_WORKSHOP = 11          # 创意工坊展柜（workshopitemsforshowcase）
SHOWCASE_MY_WORKSHOP = 12       # 我的创意工坊展柜（myworkshopitemsforshowcase）
SHOWCASE_ART = 13               # 艺术作品展柜
SHOWCASE_VIDEO = 14             # 视频展柜

# 工具产出物（AppID 480 的工坊 GIF）默认挂载类型
DEFAULT_SHOWCASE_TYPE = SHOWCASE_MY_WORKSHOP

# 作品类展柜的弹窗源类型（iframe publishedfilebrowsepopup/<strType>/）
PICKER_SOURCE = {
    SHOWCASE_WORKSHOP: "workshopitemsforshowcase",
    SHOWCASE_MY_WORKSHOP: "myworkshopitemsforshowcase",
    SHOWCASE_ART: "myworkshopitemsforshowcase",
    SHOWCASE_VIDEO: "myworkshopitemsforshowcase",
}

ENDPOINT = "ajaxsetshowcaseconfig"


def endpoint(profile_url: str) -> str:
    """拼接落库端点。``profile_url`` 形如 ``https://steamcommunity.com/id/EN54188/``。"""
    base = profile_url.rstrip("/") + "/"
    return base + ENDPOINT


def build_config(
    showcase_type: int,
    purchaseid: Any,
    slot: int,
    appid: Any,
    publishedfileid: Any,
    sessionid: str,
) -> dict[str, str]:
    """构造 ``ajaxsetshowcaseconfig`` 表单参数。

    ``purchaseid`` 真机为字符串 ``'0'``；其余字段按类型透传。空值字段不剔除——
    服务端按 customization_type 解释，缺失的作品键由服务端忽略。
    """
    params: dict[str, str] = {
        "customization_type": str(showcase_type),
        "purchaseid": str(purchaseid),
        "slot": str(slot),
        "sessionid": sessionid,
    }
    if appid is not None:
        params["appid"] = str(appid)
    if publishedfileid is not None:
        params["publishedfileid"] = str(publishedfileid)
    return params


def parse_slot_json(text: str | None) -> dict[str, Any]:
    """解析槽位 ``data-slotjson`` 属性；非法/空内容返回空字典。"""
    if not text:
        return {}
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def slot_map(slotjsons: list[str | None]) -> dict[int, dict[str, Any]]:
    """把一组 ``data-slotjson`` 映射为 ``{slot: 槽位数据}``，按 slot 编号去重。"""
    result: dict[int, dict[str, Any]] = {}
    for raw in slotjsons:
        data = parse_slot_json(raw)
        slot = data.get("slot")
        if slot is not None:
            result[int(slot)] = data
    return result


def occupied_slots(slotjsons: list[str | None]) -> dict[int, str]:
    """已挂作品的槽位映射 ``{slot: publishedfileid}``；空槽不计入。"""
    occupied: dict[int, str] = {}
    for slot, data in slot_map(slotjsons).items():
        pfid = data.get("publishedfileid")
        if pfid:
            occupied[slot] = str(pfid)
    return occupied


def is_success(payload: Mapping[str, Any] | None) -> bool:
    """判断响应是否成功（真机 ``{"result": 1}``）。"""
    return bool(payload and int(payload.get("result", 0)) == 1)
