"""用 Nuitka 打 onefile（取代 PyInstaller 的加固路径）。

为什么要有这个而不是直接在命令行敲：参数里有七八个是"少一个就白打包"的，
敲错一次要等二十分钟才发现。理由逐条写在 ARGS 上方。

与 PyInstaller 路线的差异（都在 wj5666619/common/runtime.py 里收口）：
    Nuitka onefile 不设 sys.frozen，sys.executable 指向 %TEMP% 解包副本，
    真实 exe 只在 argv[0] —— 所以路径判定不能再照抄 PyInstaller 的写法。

用法：
    python scripts/build_nuitka.py              # 完整打包
    python scripts/build_nuitka.py --keep       # 保留 .dist/.build 便于排查
    python scripts/build_nuitka.py --dry-run    # 只打印命令
"""

import argparse
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = os.path.join(ROOT, "wj5666619", "app", "main.py")
ICON = os.path.join(ROOT, "data", "resource", "app.ico")
QM = os.path.join(ROOT, "data", "resource", "qtbase_zh_CN.qm")
OUT = os.path.join(ROOT, "dist", "nuitka")


def find_qm():
    """Qt 简体中文翻译：优先 data/resource 下的副本，其次 PySide6 安装目录。

    必须内置：装到用户机的 exe 不能指望对方有 PySide6 的 translations 目录，
    而自动更新只替换 exe —— 外置会有"老用户更新后仍是英文按钮"的问题。
    """
    if os.path.isfile(QM):
        return QM
    try:
        import PySide6
        p = os.path.join(os.path.dirname(PySide6.__file__), "translations",
                         "qtbase_zh_CN.qm")
        return p if os.path.isfile(p) else None
    except Exception:
        return None


def build_args():
    from wj5666619.version import APP_VERSION, APP_EXE_NAME

    v4 = ".".join(([x for x in APP_VERSION.split(".")] + ["0"] * 4)[:4])
    args = [
        sys.executable, "-m", "nuitka",
        "--onefile",
        # 无控制台窗口，但重定向管道仍然可写 —— --selftest-* 要靠 stdout 输出，
        # 用 disable 会把流变成 None，自检直接哑掉。（Nuitka 的 hide 专为此设）
        "--windows-console-mode=hide",
        "--enable-plugin=pyside6",
        "--assume-yes-for-downloads",
        # 丢掉 docstring 与 assert（等价 -OO）。本项目每个模块都写着
        # 「不负责 / 调用方」这种内部设计说明，发布版不该原文躺在二进制里。
        "--python-flag=-OO",
        "--output-dir=" + OUT,
        "--output-filename=" + APP_EXE_NAME + ".exe",
        # 不把这些大件拖进来：imageio 自带一份 100MB 的 ffmpeg 副本，
        # 运行时永远走外置 data/bin，拖进来纯属白背体积。
        "--nofollow-import-to=imageio_ffmpeg",
        "--nofollow-import-to=imageio",
        "--nofollow-import-to=numpy",
        "--nofollow-import-to=matplotlib",
        "--nofollow-import-to=scipy",
        "--nofollow-import-to=pandas",
        "--nofollow-import-to=pytest",
        "--nofollow-import-to=tkinter",
        # selenium 的 CDP 客户端是运行期动态导入，静态分析抓不到
        "--include-package=selenium.webdriver",
        # 文件属性：安装包和 exe 的版本号必须一致，否则右键属性和卸载列表对不上
        "--windows-file-version=" + v4,
        "--windows-product-version=" + v4,
        "--windows-company-name=SteamCanvas",
        "--windows-product-name=SteamCanvas",
        "--file-description=Steam 主页美化工具箱",
    ]
    if os.path.isfile(ICON):
        args.append("--windows-icon-from-ico=" + ICON)
    qm = find_qm()
    if qm:
        # 放到内置资源根目录，运行时由 runtime.find_bundled("qtbase_zh_CN.qm") 找
        args.append("--include-data-files=%s=qtbase_zh_CN.qm" % qm)
    else:
        print("!! 警告：找不到 qtbase_zh_CN.qm，打包后 Qt 内置对话框会是英文")
    args.append(ENTRY)
    return args


def main():
    from wj5666619.version import APP_EXE_NAME
    ap = argparse.ArgumentParser(description="Nuitka 打包 wj5666619")
    ap.add_argument("--keep", action="store_true", help="保留中间产物，便于排查")
    ap.add_argument("--dry-run", action="store_true", help="只打印命令")
    args = ap.parse_args()

    cmd = build_args()
    if not args.keep:
        cmd.insert(3, "--remove-output")
    if args.dry_run:
        print(" ".join(cmd))
        return

    print("[1/2] Nuitka 编译（首次会下载 C 编译器，之后走缓存）")
    t0 = time.time()
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit("!! 编译失败，退出码 %d" % r.returncode)

    exe = os.path.join(OUT, APP_EXE_NAME + ".exe")
    if not os.path.isfile(exe):
        sys.exit("!! 没找到产物：" + exe)
    size = os.path.getsize(exe) / 1048576
    print("[2/2] 完成：dist/nuitka/%s.exe  %.1f MB  耗时 %.1f 分钟"
          % (APP_EXE_NAME, size, (time.time() - t0) / 60))


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    main()
