"""子进程启动标志。

不负责：不负责具体命令构造。
调用方：media.ffmpeg、services"""

import sys



# Windows 下禁止 subprocess 为控制台程序另开黑色窗口
NW = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
