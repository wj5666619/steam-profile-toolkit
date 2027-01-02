"""版本号与版本比较的唯一来源。

不负责：不做更新下载、不弹窗。
调用方：全部模块"""

import re


# 对外显示名与版本号。
APP_TITLE = "SteamCanvas · Steam 主页美化工具箱  v2.2.20"


# ---------------------------------------------------------------- 更新配置 ----
# 对外发布版本（设置页与检查更新显示）。version.json 里 version 字段
# 比它大就提醒用户更新。发版时只改这里一个数字即可。
APP_VERSION = "2.2.20"

# 对外可执行产物文件名（不含扩展名）。注意：这只是打包后 exe 的文件名，
# 内部 Python 包目录、协议 scheme、import 名、扩展目录名仍是 wj5666619，不要混。
APP_EXE_NAME = "SteamCanvas"

# 基线版本：v2.1（2026-12-22）。
BASELINE_VERSION = "2.1"

# 项目仓库地址（关于页与更新发布页使用）。
UPSTREAM_URL = "https://github.com/wj5666619/steam-profile-toolkit"
UPSTREAM_SITE = "https://github.com/wj5666619"


def parse_version(text):
    """把 'v1.2.0' / '1.2' 拆成可比较的整数元组 (1,2,0)。"""
    nums = re.findall(r"\d+", str(text or ""))
    return tuple(int(n) for n in nums) if nums else (0,)


def version_newer(remote, local=None):
    """remote 是否比 local 新。local 默认本机 APP_VERSION。"""
    return parse_version(remote) > parse_version(local or APP_VERSION)
