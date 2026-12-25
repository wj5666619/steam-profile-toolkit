"""--selftest 的打包环境自检。

不负责：不做运行时监控、不修任何问题，只把观察到的事实写进 _selftest.txt。
调用方：app.main

分两段写：环境段（路径解析 + ffmpeg 来源）几毫秒、不联网；selenium 段要起
浏览器、依赖驱动与网络，慢且易受环境影响。分开写，出问题时一眼能看出该查
哪一头——"打包后 ffmpeg 用的是哪份"和"上传功能能不能起"是两类故障。
"""

import os
import sys
import time
import urllib.request

# 注意：这里不 import services.workshop —— 它链到 selenium。
# 环境段（--selftest-env）应能在没装 selenium 的机器上跑出结果，
# 所以业务依赖一律放到 _selftest_selenium() 内部。

# 网络段的目标站点：抓取背景功能真正会碰的三个，少一个都算测不全。
# steam.design 是用户常粘的预览页，网易云/QQ 音乐要先抓页面再取封面。
NET_TARGETS = (
    ("steam.design", "https://steam.design/"),
    ("music.163.com", "https://music.163.com/"),
    ("y.qq.com", "https://y.qq.com/"),
)


def _selftest_output_path():
    """打包态写 exe 同目录；开发态写项目根（不能写进 wj5666619/app/，那是包目录）。"""
    from wj5666619.common.paths import app_root_dir
    return os.path.join(app_root_dir(), "_selftest.txt")


def _selftest_env(lines):
    """环境段：路径解析、外置资源到位情况、ffmpeg 实际用的是哪一份。"""
    from wj5666619.common import runtime
    from wj5666619.common.paths import app_root_dir, settings_path, text_template_path
    from wj5666619.media.ffmpeg.locate import ffmpeg_path

    from wj5666619.common.edition import AUTHOR
    lines.append("edition: " + ("author" if AUTHOR else "public"))
    kind = runtime.packer()
    lines.append("packer: " + kind)
    lines.append("frozen: " + str(runtime.is_packed()))
    if runtime.is_packed():
        lines.append("exe: " + str(runtime.exe_path()))
        lines.append("bundle: " + str(runtime.bundle_dir()))
        child_env = os.environ.copy()
        runtime.clear_bundle_environment(child_env)
        lines.append("child environment isolated: " + str(len(child_env) == len(os.environ)))

    root = app_root_dir()
    lines.append("app_root: " + root)

    # 外置资源缺失不会崩，但对应功能不可用 —— 值得一眼看到
    for key, path in (("settings", settings_path()),
                      ("templates", text_template_path())):
        lines.append(f"{key}: {'OK' if os.path.exists(path) else 'MISSING'} {path}")

    # 重点：确认用的是外置 data/bin/ffmpeg.exe，不是 exe 内嵌的旧副本
    ff = ffmpeg_path()
    expected = os.path.join(root, "data", "bin", "ffmpeg.exe")
    same = os.path.normcase(os.path.abspath(ff)) == os.path.normcase(os.path.abspath(expected))
    lines.append("ffmpeg: " + ff)
    lines.append("ffmpeg external: " + str(same))
    try:
        import subprocess
        out = subprocess.run([ff, "-hide_banner", "-version"],
                             capture_output=True, text=True, timeout=15)
        first = (out.stdout or out.stderr or "").splitlines()
        lines.append("ffmpeg version: " + (first[0] if first else "??"))
    except Exception as e:
        lines.append("ffmpeg run FAILED: " + repr(e))

    # 智能抠图资产：onnxruntime 运行库 + BiRefNet 模型文件，缺一项抠图即不可用
    try:
        import onnxruntime  # noqa: F401
        ort_status = "OK"
    except Exception as e:
        ort_status = "MISSING (" + repr(e) + ")"
    lines.append("onnxruntime: " + ort_status)
    from wj5666619.media.image.cutout import cutout_model_path
    model = cutout_model_path()
    lines.append("cutout model: " + ("OK" if os.path.isfile(model) else "MISSING") + " " + model)

    # 上传功能依赖本机浏览器（Chrome 或 Edge 任一可用即可）
    browsers = {
        "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "chrome_x86": r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    }
    found = [name for name, p in browsers.items() if os.path.isfile(p)]
    lines.append("browser: " + (", ".join(found) if found else "MISSING（未找到 Chrome / Edge）"))


def _selftest_net(lines):
    """网络段：代理配置 + 三个关键站点连通性。

    「获取背景失败」在过去有两种完全不搭界的原因：站点不可达，和本机代理
    端口没在监听（日志里都只是一行 10061）。这一段把两者分开——先报代理状态，
    再逐站点实测，失败时直接用 common.net.describe() 的结论。
    """
    from wj5666619.common.net import UA_CHROME
    from wj5666619.common.net import describe
    from wj5666619.common.net import proxy_summary

    lines.append("proxy: " + proxy_summary())
    lines.append("--- 连通性（timeout 15s） ---")
    for name, url in NET_TARGETS:
        started = time.time()
        cost = lambda: f"{time.time() - started:.1f}s"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA_CHROME})
            with urllib.request.urlopen(req, timeout=15) as resp:
                code = getattr(resp, "status", None) or resp.getcode()
            lines.append(f"{name}: HTTP {code} ({cost()})")
        except Exception as e:
            lines.append(f"{name}: 失败 ({cost()}) — {describe(e)}")


def _selftest_selenium(lines):
    """selenium 段：驱动能否启动、扩展能否加载。慢，依赖网络与浏览器。"""
    from wj5666619.services.workshop.constants import STEAM_GIF_EXTENSION_ID
    from wj5666619.services.workshop.constants import WORKSHOP_URL
    from wj5666619.services.workshop.uploaders import UploadWorker

    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        lines.append("selenium import: OK")
        lines.append("selenium version: " + __import__("selenium").__version__)
        from selenium.webdriver.edge.options import Options as Opt
        opt = Opt()
        opt.page_load_strategy = "eager"
        d = webdriver.Edge(options=opt)
        lines.append("driver start: OK")
        d.get(WORKSHOP_URL)
        lines.append("open workshop: " + d.current_url[:90])
        d.quit()
        # 打包后再验一次「扩展加载」这条新路线：
        # Chrome 走浏览器级 CDP（websocket-client），Edge 走 --load-extension。
        ext = UploadWorker._find_chat_extension_dir()
        lines.append("extension dir: " + str(ext))
        if ext:
            for browser in ("chrome", "edge"):
                try:
                    w = UploadWorker([], browser, "", mode="workshop")
                    drv = w._new_driver(ext)
                    try:
                        drv.get("chrome-extension://" + STEAM_GIF_EXTENSION_ID + "/popup.html")
                        ok = bool(drv.find_elements(By.ID, "uploadBtn"))
                        lines.append(f"{browser} extension loaded: {ok}")
                    finally:
                        drv.quit()
                except Exception as e:
                    lines.append(f"{browser} extension FAILED: {e!r}")
        lines.append("selenium RESULT: OK")
    except Exception as e:
        lines.append("selenium RESULT: FAIL - " + repr(e))


def run_selftest(with_selenium=True, with_net=False):
    """写 _selftest.txt。

    三段互相独立，任一失败不影响其余段的结论：
      · 环境段  始终写（路径解析、外置资源、ffmpeg 来源）
      · 网络段  --selftest-net
      · selenium 段  --selftest
    """
    lines = []
    _selftest_env(lines)
    if "--check-cutout" in sys.argv:
        from PIL import Image
        from wj5666619.common.paths import resource_path, workshop_skin_path, workshop_manager_path
        from wj5666619.media.image.cutout import subject_mask
        with Image.open(resource_path("data/resource/app.png")) as image:
            mask = subject_mask(image)
            if mask.size != image.size or not mask.getbbox():
                raise RuntimeError("Empty cutout")
        lines.append("cutout: OK")
        lines.append("workshop skin: " + str(workshop_skin_path().is_file()))
        lines.append("workshop manager: " + str(workshop_manager_path().is_file()))
    if with_net:
        _selftest_net(lines)
    if with_selenium:
        _selftest_selenium(lines)
    with open(_selftest_output_path(), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    # 开发态直接回显，省一次 cat；打包态 sys.stdout 可能是 None
    if sys.stdout is not None:
        print("\n".join(lines), flush=True)
