"""纯格式化：体积、时长、颜色。

不负责：不涉及任何 Qt。
调用方：界面与日志"""





def human_size(n):
    if n >= 1024 * 1024:
        return f"{n / 1024 / 1024:.2f} MB"
    return f"{n / 1024:.0f} KB"




def fmt_time(sec):
    """秒 → HH:MM:SS（轨道刻度和时长标签用）。"""
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"




# ---------------------------------------------------------------- 通用算法 ----
def hex_rgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
