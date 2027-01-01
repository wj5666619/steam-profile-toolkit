"""主页快照：把当前 Steam 主页的展柜排版存成本地预设，供日后一键切回。

快照记录每个已占用槽位的回挂要素（展柜类型 / appid / 作品 ID / 购买 ID），
不复制作品本体；切回时按保存的槽位原样 POST 回主页。

不负责：浏览器读取与回挂（jobs 层）；本模块不碰 Qt。
调用方：jobs.profile_preset
"""
import json
import os
import uuid
from datetime import datetime

from wj5666619.common.paths import app_root_dir
from wj5666619.services.workshop.showcase import slot_map

PRESET_REL = os.path.join("data", "profile_presets.json")


def preset_path():
    """快照 JSON 的完整路径（用户数据，不随更新覆盖）。"""
    return os.path.join(app_root_dir(), PRESET_REL)


def load_presets():
    """读取快照列表；文件缺失/损坏时返回空列表，绝不崩溃。"""
    path = preset_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [p for p in (normalize_preset(x) for x in data) if p]
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return []


def save_presets(items):
    """原子写回快照列表；自动建 data 目录。返回是否成功。"""
    path = preset_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump([normalize_preset(p) for p in items], f,
                      ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def _normalize_slot(slot_no, raw):
    """规整单个槽位记录；空作品 ID 返回 None。兼容旧版「槽位→ID 字符串」。"""
    if isinstance(raw, str):
        pfid = raw.strip()
        return {"type": None, "appid": "", "pfid": pfid, "purchaseid": "0"} if pfid else None
    if not isinstance(raw, dict):
        return None
    pfid = str(raw.get("pfid") or raw.get("publishedfileid") or "").strip()
    if not pfid:
        return None
    return {
        "type": raw.get("type") if raw.get("type") is not None
        else raw.get("customization_type"),
        "appid": str(raw.get("appid") or "").strip(),
        "pfid": pfid,
        "purchaseid": str(raw.get("purchaseid") or "0"),
    }


def normalize_preset(raw):
    """校验并规整一条快照；字段缺失/非法返回 None。

    slots 形如 ``{"0": {"type":12,"appid":"480","pfid":"...","purchaseid":"0"}}``，
    键为槽位号字符串；兼容旧版 ``{"0": "作品ID"}``。
    """
    if not isinstance(raw, dict):
        return None
    slots = raw.get("slots")
    if not isinstance(slots, dict):
        return None
    clean_slots = {}
    for slot, record in slots.items():
        try:
            slot_no = int(slot)
        except (TypeError, ValueError):
            continue
        record = _normalize_slot(slot_no, record)
        if record is not None:
            clean_slots[str(slot_no)] = record
    return {
        "id": str(raw.get("id") or uuid.uuid4().hex),
        "name": str(raw.get("name") or "主页快照").strip()[:60],
        "steamid": str(raw.get("steamid") or "").strip(),
        "steam_name": str(raw.get("steam_name") or "").strip()[:40],
        "captured_at": str(raw.get("captured_at") or "").strip(),
        "slots": dict(sorted(clean_slots.items(), key=lambda kv: int(kv[0]))),
    }


def build_snapshot(identity, slotjsons, name=None):
    """从主页槽位 JSON 列表构造一条快照。

    identity: ``{id, name}``（profiles.identify 结果，可为 None）；
    slotjsons: 页面上 ``data-slotjson`` 属性字符串列表。
    """
    identity = identity or {}
    slots = {}
    for slot, data in slot_map(list(slotjsons or [])).items():
        pfid = data.get("publishedfileid")
        if not pfid:
            continue
        slots[str(slot)] = {
            "type": data.get("customization_type"),
            "appid": data.get("appid"),
            "pfid": str(pfid),
            "purchaseid": str(data.get("purchaseid") or "0"),
        }
    return {
        "id": uuid.uuid4().hex,
        "name": (str(name).strip() if name else "")
        or f"主页快照 {datetime.now():%Y-%m-%d %H:%M}",
        "steamid": str(identity.get("id") or "").strip(),
        "steam_name": str(identity.get("name") or "").strip()[:40],
        "captured_at": datetime.now().isoformat(timespec="seconds"),
        "slots": slots,
    }


def add_preset(snapshot):
    """追加一条快照并落盘；返回规整后的快照，失败返回 None。"""
    preset = normalize_preset(snapshot)
    if preset is None:
        return None
    items = load_presets()
    items.append(preset)
    return preset if save_presets(items) else None


def get_preset(preset_id):
    """按 id 取快照；不存在返回 None。"""
    for p in load_presets():
        if p["id"] == str(preset_id):
            return p
    return None


def remove_preset(preset_id):
    """删除指定快照；返回是否删到了。"""
    items = [p for p in load_presets() if p["id"] != str(preset_id)]
    return bool(save_presets(items))
