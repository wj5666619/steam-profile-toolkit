"""通用用户偏好读写（data/settings.json）。

职责：settings.json 里除主题之外的开关/选项统一从这里存取。
主题偏好仍由 ui.theme.apply 自行读写，本模块不介入，避免两套写法互相覆盖。

不负责：不做业务判断、不弹界面；损坏/只读一律静默降级，绝不崩在启动阶段。
调用方：app.shell、ui.dialogs.settings
"""

import json
import os

from wj5666619.common.paths import settings_path


def load_prefs():
    """读取全部偏好；文件缺失或损坏时返回空 dict，绝不抛异常。"""
    path = settings_path()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write(prefs):
    path = settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(prefs, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass


def get_pref(key, default=None):
    return load_prefs().get(key, default)


def set_pref(key, value):
    """写入单个偏好，保留文件里已有的其它键。"""
    prefs = load_prefs()
    prefs[key] = value
    _write(prefs)


def get_bool(key, default=False):
    val = load_prefs().get(key, default)
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("1", "true", "yes", "on")
