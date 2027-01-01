"""文字模板的持久化。

不负责：不负责主题偏好（见 ui.theme）。
调用方：ui.dialogs、app"""

import json
import os

from wj5666619.common.paths import text_template_path


# 首次启动（JSON 还不存在）时写入的默认预设：音乐播放条
DEFAULT_TEXT_TEMPLATES = [
    "─────────────────⚪──────────────────────────\n"
    "◄◄⠀▐▐ ⠀►►⠀⠀　　⠀₀:₄₄ / ₁:₃₂　　 ──○─ 🔊⠀　　　ᴴᴰ ⚙ ❐⊏⊐"
]




def load_text_templates():
    """读取预设文字列表；文件不存在时初始化默认预设，损坏时当空列表，绝不崩溃。"""
    path = text_template_path()
    if not os.path.exists(path):
        # 首次运行：把默认预设落盘。之后用户删光也不会再被加回来。
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_TEXT_TEMPLATES, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return [str(x) for x in DEFAULT_TEXT_TEMPLATES if str(x).strip()]
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [str(x) for x in data if str(x).strip()]
    except Exception:
        pass
    return []




def save_text_templates(items):
    """写回预设文字列表，自动建 data/template 目录。"""
    path = text_template_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(list(items), f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except Exception:
        return False
