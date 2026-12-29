"""全项目唯一的路径解析。

不负责：不创建目录、不读写文件。
调用方：全部模块"""

import os
from pathlib import Path

from wj5666619.common import runtime

# 更新源配置：exe 同目录 data/update.json，用户可在里面填 Gitee version.json 直链，
# 换地址不用重新打包。未配置或拉取失败一律静默，绝不打扰用户。
UPDATE_CONFIG_REL = os.path.join("data", "update.json")




def update_config_path():
    return os.path.join(app_root_dir(), UPDATE_CONFIG_REL)




# ------------------------------------------------------------ 自动更新骨架 ----
# 下载的新版 exe 暂存目录（exe 同目录 data/update/，与外置资源同级）
UPDATE_DOWNLOAD_REL = os.path.join("data", "update")




def update_download_dir():
    return os.path.join(app_root_dir(), UPDATE_DOWNLOAD_REL)




# 预设文字模板：exe 同目录 data/template/text template.json（开发态放源码目录）
TEXT_TEMPLATE_REL = os.path.join("data", "template", "text template.json")




def app_root_dir():
    """程序根目录：打包后是 exe 所在目录，开发时是项目根目录（含 wj5666619/ 与入口脚本）。

    开发态判定不能依赖"本文件所在目录叫什么"：拆分后本文件位于 wj5666619/common/，
    按目录名判断会把 wj5666619/common 当成程序根，data/ 与配置文件全写错位置，
    而且打包态走 runtime 分支不受影响，这个错误只在开发时出现，更难发现。
    改为向上寻找项目标记，并支持 WJ5666619_ROOT 环境变量覆盖（便携版/测试用）。

    打包态由 common.runtime 定位 exe 所在目录。
    """
    if runtime.is_packed():
        return runtime.exe_dir()

    override = os.environ.get("WJ5666619_ROOT")
    if override and os.path.isdir(override):
        return os.path.abspath(override)

    here = os.path.dirname(os.path.abspath(__file__))
    cur = here
    for _ in range(6):
        if os.path.isdir(os.path.join(cur, "wj5666619")) and (
                os.path.exists(os.path.join(cur, "wj5666619_app.py"))
                or os.path.exists(os.path.join(cur, "wj5666619.spec"))):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    # 兜底：旧布局（单文件与 data/ 同级）
    return here




def text_template_path():
    """预设文字模板 JSON 的完整路径。"""
    return os.path.join(app_root_dir(), TEXT_TEMPLATE_REL)




def workshop_manager_path():
    return Path(__file__).resolve().parents[2] / "data/resource/extension/wj5666619-manager/manager.js"


def workshop_skin_path():
    """The Workshop skin ships with the executable and belongs to the client."""
    return Path(__file__).resolve().parents[2] / "data" / "resource" / "workshop-skin.js"


def resource_path(rel):
    """外置资源路径：始终从 exe / 源码同目录读，方便直接替换头像，不内嵌进 exe。"""
    return os.path.join(app_root_dir(), str(rel).replace("/", os.sep))


def bundled_resource(rel):
    """内置资源路径：优先 PyInstaller 解包目录（_MEIPASS），开发态回落源码目录。

    与 resource_path 的区别：这部分资源被打进 exe，裸 exe 也能读到；
    用于窗口图标 / 头像兜底图这种「不能依赖外置 data 目录」的资源。
    找不到时返回 None，调用方自行跳过。
    """
    rel = str(rel).replace("/", os.sep)
    return runtime.find_bundled(rel)


def gifsicle_path():
    """定位 gifsicle：优先外置 data/bin/gifsicle.exe（随安装器分发），否则退到系统 PATH。

    置于 common/ 而非 media/ffmpeg/：media/image 与 media/ffmpeg 互不 import，
    智能压缩（media/image）不能跨层依赖 ffmpeg 定位模块。
    """
    external = os.path.join(app_root_dir(), "data", "bin", "gifsicle.exe")
    if os.path.isfile(external):
        return external
    return "gifsicle"


def steam_browser_root():
    """浏览器专用 profile 根目录（本机数据，不随安装包分发）。

    优先 LOCALAPPDATA，缺失时回退用户主目录下的 AppData/Local。
    与浏览器默认 profile 隔离，避免清掉用户日常登录态。
    """
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = str(Path.home() / "AppData" / "Local")
    return Path(base) / "SteamCanvas" / "BrowserProfiles"




def settings_path():
    return os.path.join(app_root_dir(), "data", "settings.json")


def export_history_path():
    """最近导出记录 JSON 的完整路径（本地用户数据，不打包、不被更新覆盖）。"""
    return os.path.join(app_root_dir(), "data", "export_history.json")


# ---------------------------------------------------------------- 导出不覆盖 ----
def indexed_name(path, idx):
    """在扩展名前插入序号：idx=0 保持原名，1 → xxx_1.png，2 → xxx_2.png。"""
    if not idx:
        return os.fspath(path)
    stem, ext = os.path.splitext(os.fspath(path))
    return f"{stem}_{idx}{ext}"




def unique_batch(make_names):
    """整套批量导出共用同一个序号，避免出现一半原名一半 _1。

    make_names(idx) -> 该序号下全部目标路径（idx=0 表示原名）。
    返回 (实际序号, 路径列表)：取所有路径都不存在的最小非负整数。
    """
    idx = 0
    while True:
        paths = [os.fspath(p) for p in make_names(idx)]
        if not any(os.path.exists(p) for p in paths):
            return idx, paths
        idx += 1




def unique_path(path):
    """单个导出文件不重名：空闲用原名，已存在依次用 原名_1、原名_2…"""
    return unique_batch(lambda i: [indexed_name(path, i)])[1][0]
