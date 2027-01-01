"""最近导出记录（本地纯 JSON，不打包进 exe，更新时不覆盖）。

职责：记录每次成功导出的作品文件，供桌面端「最近导出」面板回看、打开目录或复制路径。
不负责：不弹窗、不判断导出是否成功（由调用方在写出文件后再调用 record）；不做业务分类。
损坏/只读一律静默降级，绝不崩在导出链路里。
调用方：各导出 widget / job，以及 ui 历史面板。
"""

import json
import os
from datetime import datetime

from wj5666619.common.paths import export_history_path

MAX_ENTRIES = 50


def _read_raw():
    path = export_history_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _write_raw(rows):
    path = export_history_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass


def load():
    """读取历史记录，按时间倒序（最新在前）。条目缺字段时补齐。"""
    rows = []
    for r in _read_raw():
        if not isinstance(r, dict):
            continue
        rows.append({
            "kind": str(r.get("kind") or ""),
            "title": str(r.get("title") or ""),
            "path": str(r.get("path") or ""),
            "created_at": str(r.get("created_at") or ""),
            "size": int(r.get("size") or 0),
        })
    rows.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    return rows


def record(kind, title, path):
    """记录一次导出成功。同一文件路径去重并置顶；文件不存在则不记录。

    kind: 简短分类（PNG / GIF / 贴图 / 模板…）；title: 展示名；path: 导出文件绝对路径。
    """
    path = os.fspath(path or "")
    if not path or not os.path.exists(path):
        return
    try:
        size = os.path.getsize(path)
    except OSError:
        size = 0
    now = datetime.now().isoformat(timespec="seconds")
    entry = {
        "kind": str(kind or ""),
        "title": str(title or ""),
        "path": path,
        "created_at": now,
        "size": size,
    }
    rows = [r for r in _read_raw() if isinstance(r, dict) and r.get("path") != path]
    rows.insert(0, entry)
    _write_raw(rows[:MAX_ENTRIES])


def clear():
    _write_raw([])


def remove(path):
    rows = [r for r in _read_raw() if isinstance(r, dict) and r.get("path") != path]
    _write_raw(rows)
