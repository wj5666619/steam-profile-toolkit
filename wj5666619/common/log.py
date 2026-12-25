"""崩溃日志落盘。

不负责：不做日志聚合或上传。
调用方：app.main"""

import faulthandler
import os
import sys
import traceback

from wj5666619.common.paths import app_root_dir



def _crash_path():
    """崩溃日志文件路径：打包后放 exe 同目录，开发时放项目根目录。"""
    base = app_root_dir()
    return os.path.join(base, "_crash_log.txt")




def _install_crash_handler():
    """把 Python 异常和 C 级崩溃（段错误）都写进文件，打包无控制台时唯一线索。"""
    p = _crash_path()
    try:
        fh = open(p, "a", encoding="utf-8", buffering=1)
        faulthandler.enable(file=fh)
        faulthandler.log_all_threads = True
        def _hook(etype, value, tb):
            fh.write("\n===== PYTHON EXCEPTION =====\n")
            traceback.print_exception(etype, value, tb, file=fh)
            fh.write("\n===== END =====\n")
            fh.flush()
        sys.excepthook = _hook
        fh.write(f"\n\n########## 启动 {__import__('time').strftime('%H:%M:%S')} ##########\n")
        return fh
    except Exception:
        return None
