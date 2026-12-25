"""ffmpeg 可执行文件定位。

不负责：不执行转码。
调用方：media.ffmpeg.run、probe"""

import os

from wj5666619.common import runtime
from wj5666619.common.paths import app_root_dir



# ---------------------------------------------------------------- ffmpeg ----
def ffmpeg_path():
    """定位 ffmpeg：优先外置 data/bin/ffmpeg.exe（随安装器分发，更新时不重下）。

    查找顺序：
      1. 外置 <程序根目录>/data/bin/ffmpeg.exe —— 正式发布走这个，约 100MB 不进 exe，
         自动更新只换主程序 exe、ffmpeg 留在原地，省流量。
      2. 旧版内嵌 bin/ —— 兼容还没升级的旧安装包（PyInstaller 的解包目录，由 common.runtime.find_bundled 统一寻址）。
      3. imageio-ffmpeg —— 开发态直接跑源码时用。
      4. 系统 PATH 里的 ffmpeg —— 最后兜底。
    """
    # ① 外置优先：开发态是源码目录/data/bin，打包态是 exe 所在目录/data/bin
    external = os.path.join(app_root_dir(), "data", "bin", "ffmpeg.exe")
    if os.path.isfile(external):
        return external
    # ② 旧版内嵌目录兜底（兼容老安装包）
    if runtime.is_packed():
        bindir = os.path.dirname(runtime.find_bundled(
            os.path.join("bin", "ffmpeg.exe")) or "")
        if bindir and os.path.isdir(bindir):
            exact = os.path.join(bindir, "ffmpeg.exe")
            if os.path.exists(exact):
                return exact
            for f in sorted(os.listdir(bindir)):
                if f.lower().startswith("ffmpeg") and f.lower().endswith(".exe"):
                    return os.path.join(bindir, f)
    # ③ 开发态 imageio-ffmpeg
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        # ④ 系统 PATH 兜底
        return "ffmpeg"
