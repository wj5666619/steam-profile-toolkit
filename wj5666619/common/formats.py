"""输入文件扩展名白名单。

不负责：不做实际探测。
调用方：界面、jobs"""




STATIC_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


VIDEO_EXTS = (".mp4", ".webm", ".gif", ".mkv", ".mov")


ALL_EXTS = STATIC_EXTS + VIDEO_EXTS


GIF_INPUT_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm", ".mkv", ".mov")


QUINT_INPUT_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp",
                    ".gif", ".mp4", ".webm", ".mkv", ".mov")
