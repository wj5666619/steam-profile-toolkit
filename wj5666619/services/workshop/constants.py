"""创意工坊上传承约常数。

不负责：不含流程逻辑。
调用方：services.workshop.uploaders"""




# ---- 创意工坊上传 ----
# 【2026-12-07 修正】旧的 edititem 表单页路线已失效：
# 插件 popup.js 原话——Valve 把 consumer_app_id / file_type 签进了艺术表单，
# 旧页面技巧现在只会产出 artwork（我们一直传进「艺术展柜」的根因）。
# 插件现在的工坊路线是 Steam Chat 上传器：
#   https://steamcommunity.com/chat/?steamprofile_video=workshop
# 由扩展在聊天页注入上传 UI（#sp-video-uploader，MAIN world），
# 走 Steam CM 的 Cloud.BeginHTTPUpload + 发布，file_type=0 / consumer_app_id=480，
# 不再依赖网页表单里的隐藏字段。用 Selenium 加载同一个扩展，
# 驱动它的上传 UI，行为与用户手点插件完全一致。
WORKSHOP_URL = "https://steamcommunity.com/sharedfiles/edititem/767/3/"   # 仅保留给自检/参考


CHAT_WORKSHOP_URL = "https://steamcommunity.com/chat/?steamprofile_video=workshop"


CHAT_UPLOADER_ID = "sp-video-uploader"


STEAM_GIF_EXTENSION_ID = "jeoaabmjgoolmbhimhimihpkcmdhhlaj"


# 【v1.1】扩展不再要求用户自己装：这份解压态副本随安装包一起分发，
# Selenium 直接从程序目录「加载已解压的扩展」。manifest.json 里带 key，
# 所以加载出来的扩展 ID 和商店版完全一致，注入的脚本行为也一样。
# 见 uploaders._find_chat_extension_dir 与 licenses/steam-gif-uploader.md。
BUNDLED_EXTENSION_DIR = "data/resource/extension/steam-gif-uploader"


# 扩展的商店页：只用于兜底提示（国区打不开，不要让用户以为这是必装步骤）
STEAM_GIF_EXTENSION_STORE = (
    "https://chromewebstore.google.com/detail/jeoaabmjgoolmbhimhimihpkcmdhhlaj")


UPLOAD_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")
