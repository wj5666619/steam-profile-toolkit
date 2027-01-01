# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：onefile + 外置 data/。

四条关键决策（其余都是默认值，能少写就不写）：

1. `excludes` 掉 imageio_ffmpeg —— 这是「内置 ffmpeg」误会的来源。
   locate.py 里有一句 `import imageio_ffmpeg` 兜底，PyInstaller 会顺着它
   把 imageio_ffmpeg 自带的那份 ffmpeg 二进制（约 100MB）打进 exe。
   程序运行时仍然优先用外置 data/bin/ffmpeg.exe，所以这份内置副本永远
   不会被用到，纯属白背体积、还让「更新只换 exe」失去意义。
   排除后打包态自动落到第 4 档（系统 PATH）兜底，开发态不受影响。

2. `data/` 一律不进包 —— ffmpeg、图标、字体、驱动、模板、settings.json
   全外置。自动更新只替换 exe，外置资源原地不动，用户改过的配置不被覆盖。

3. `qtbase_zh_CN.qm` 必须内置 —— 它在 PySide6 安装目录里，不是用户资源，
   也不能指望用户机上有。不打进 _MEIPASS，颜色选择器等 Qt 内置对话框
   会退回英文按钮。

4. 不开 UPX —— 对 Qt 的 DLL 压缩后启动明显变慢，且偶发加载失败。
   体积靠排除 imageio_ffmpeg 就能省下 100MB，不需要 UPX。

5. `optimize=2`（等价 python -OO）—— 编译时丢掉所有 docstring 和 assert。
   本项目每个模块的 docstring 都写着「不负责 / 调用方」这种内部设计说明，
   实测 69 个模块里有 47 个带这类文字，打包后会原文躺在 exe 的常量池里，
   任何用 PyInstaller 自带读取器的人都能读出来。丢掉它们不影响运行
   （已确认全项目无 __doc__ 依赖），是闭源发布时成本最低的一步清理。
"""

import os
import re

from PyInstaller.utils.hooks import collect_submodules

SPEC_DIR = SPECPATH            # spec 所在目录 = 项目根
ENTRY = os.path.join(SPEC_DIR, "wj5666619_app.py")
ICON = os.path.join(SPEC_DIR, "data", "resource", "app.ico")


def _read_version(key):
    with open(os.path.join(SPEC_DIR, "wj5666619", "version.py"),
              encoding="utf-8") as f:
        src = f.read()
    m = re.search(key + r'\s*=\s*"([^"]+)"', src)
    return m.group(1) if m else ""


# 对外产物名（不含扩展名），与 version.py 保持同一来源。
EXE_NAME = _read_version("APP_EXE_NAME") or "SteamCanvas"


def _version_info_path():
    """生成 exe 的版本资源（右键属性 → 详细信息）。

    PyInstaller 不设这个参数，exe 的 FileVersion 就是空的：卸载列表、任务管理器、
    属性页缺少版本号。这里从 wj5666619/version.py 取值，与安装器的版本号保持一致。
    """
    import re
    with open(os.path.join(SPEC_DIR, "wj5666619", "version.py"),
              encoding="utf-8") as f:
        src = f.read()
    m = re.search(r'APP_VERSION\s*=\s*"([\d.]+)"', src)
    ver = (m.group(1) if m else "1.0").strip()
    parts = [int(x) for x in ver.split(".")]
    v4 = tuple((parts + [0, 0, 0, 0])[:4])
    ver4 = "%d.%d.%d.%d" % v4
    out_dir = workpath
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "version_info.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=%(v)s, prodvers=%(v)s,
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([
      StringTable('080404b0', [
        StringStruct('CompanyName', 'SteamCanvas'),
        StringStruct('FileDescription', 'Steam 主页美化工具箱'),
        StringStruct('FileVersion', '%(s)s'),
        StringStruct('InternalName', 'wj5666619'),
        StringStruct('OriginalFilename', '%(filename)s'),
        StringStruct('ProductName', 'SteamCanvas'),
        StringStruct('ProductVersion', '%(s)s')])
    ]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
""" % {"v": v4, "s": ver4, "filename": (EXE_NAME + "-author.exe") if AUTHOR else (EXE_NAME + ".exe")})
    return out

# Qt 自带简体中文翻译：开发机上有，打到 _MEIPASS 根目录（main.py 按这里找）
try:
    import PySide6
    _qm = os.path.join(os.path.dirname(PySide6.__file__), "translations",
                       "qtbase_zh_CN.qm")
    datas = [(_qm, ".")] if os.path.exists(_qm) else []
except Exception:
    datas = []

# Carry the first-party skin with exe-only updates, independently of plugin files.
datas.append((os.path.join(SPEC_DIR, "data", "resource", "workshop-skin.js"), "data/resource"))
# 品牌图标随 exe 内置：裸 exe（自动更新下载物）同级无外置 data/resource 时，
# 标题栏 / 任务栏 / 头像兜底仍能读到 logo，避免退回系统默认空白图标。
datas.append((os.path.join(SPEC_DIR, "data", "resource", "app.ico"), "data/resource"))
datas.append((os.path.join(SPEC_DIR, "data", "resource", "app.png"), "data/resource"))
manager_dir = "data/resource/extension/wj5666619-manager"
datas.append((os.path.join(SPEC_DIR, manager_dir, "manager.js"), manager_dir))

# selenium 的 CDP 客户端（websocket）等是运行期动态导入，静态分析抓不到
hiddenimports = collect_submodules("selenium.webdriver")
# websocket-client：uploaders.py 运行期 import websocket，需显式收集其子模块
hiddenimports += collect_submodules("websocket")

import sys
AUTHOR = "--author" in sys.argv
private_modules = ["wj5666619.media.image.border_design", "wj5666619.ui.widgets.artwork_panel", "wj5666619.ui.widgets.author_tools"]
a = Analysis(
    [ENTRY],
    pathex=[SPEC_DIR],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=([] if AUTHOR else private_modules) + [
        # 内置 ffmpeg（见文件头第 1 条）—— 这是本文件存在的主要理由
        "imageio_ffmpeg", "imageio",
        # 分析会误抓但运行时用不到的大件
        "matplotlib", "scipy", "pandas", "pytest",
        "tkinter", "PyQt5", "PyQt6", "PySide2",
        # 本项目只用 QtCore / QtGui / QtWidgets / QtNetwork，以下模块源码零引用
        "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtQmlModels",
        "PySide6.QtPdf", "PySide6.QtPdfWidgets",
        "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets",
        "PySide6.QtVirtualKeyboard", "PySide6.QtSvg",
        # 内嵌浏览器（WebEngine）体积大且源码零引用，一并排除，防止 addon 被整体带入
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick", "PySide6.QtWebEngineProcess",
        # 源码零引用，仅作为防间接拉入的保险（当前 PyInstaller 未收集）
        "playwright", "psycopg2", "onnx",
    ],
    noarchive=False,
    optimize=2,          # 见文件头第 5 条：丢掉 docstring，闭源发布必开
)

# ---- 未用 Qt 二进制 / PIL 插件剔除 -----------------------------------------
# excludes 只能拦 Python 模块；hook 按 Qt 依赖收集进来的 DLL / 插件仍需在这里
# 按目标路径精确剔除。已逐项核对：源码无 QML/Quick/PDF/OpenGL/VirtualKeyboard
# 引用，输入格式不含 TIFF/AVIF（common/formats.py）。
def _keep_binary(dest):
    low = dest.replace("\\", "/").lower()
    # 仅保留简体中文 Qt 翻译：其余 90 多种语言 qm 与本项目中文界面无关
    if "pyside6/translations/" in low:
        return "zh_cn" in low
    drop = (
        "pyside6/opengl32sw.dll",          # 软件 OpenGL 光栅化，QWidget 不需要
        "pyside6/qt6quick.dll",
        "pyside6/qt6qml.dll",
        "pyside6/qt6qmlmeta.dll",
        "pyside6/qt6qmlworkerscript.dll",
        "pyside6/qt6qmlmodels.dll",
        "pyside6/qt6opengl.dll",
        "pyside6/qt6virtualkeyboard.dll",
        "pyside6/qt6svg.dll",
        # PDF 文档：源码零引用
        "pyside6/qt6pdf.dll",
        "pyside6/qt6pdfquick.dll",
        "pyside6/qt6pdfwidgets.dll",
        # 内嵌浏览器 WebEngine：源码零引用，DLL / 渲染进程一律不打
        "pyside6/qt6webengine",
        "pyside6/qtwebengine",
        "pyside6/qtwebengineprocess.exe",
        # 不用的图片格式 / 触控 / 输入法插件
        "pyside6/plugins/imageformats/qtiff.dll",
        "pyside6/plugins/imageformats/qpdf.dll",
        "pyside6/plugins/imageformats/qtga.dll",
        "pyside6/plugins/imageformats/qwbmp.dll",
        "pyside6/plugins/imageformats/qicns.dll",
        "pyside6/plugins/generic/qtuiotouchplugin.dll",
        "pyside6/plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll",
        "pil/_avif.",                       # AVIF 解码插件（项目不读 AVIF）
        # selenium 自带的 macos / linux 驱动管理器在 Windows 上用不到，只留 windows 版
        "selenium/webdriver/common/macos/",
        "selenium/webdriver/common/linux-x86_64/",
        "selenium/webdriver/common/linux-arm64/",
    )
    return not any(low.startswith(x) for x in drop)


a.binaries = [b for b in a.binaries if _keep_binary(b[0])]
# Qt hook 把翻译 qm 归到 datas，需一并过滤，否则上面的 translations 规则不生效
a.datas = [b for b in a.datas if _keep_binary(b[0])]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=(EXE_NAME + "-author") if AUTHOR else EXE_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    icon=ICON if os.path.exists(ICON) else None,
    version=_version_info_path(),
)
