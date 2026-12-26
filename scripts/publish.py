"""一条命令发版：改版本号 → 打包 → 打安装包 → 生成清单 → 上传 Release。

用法：
    python scripts/publish.py 1.4 --notes "修复 GIF 首帧颜色偏移"
    python scripts/publish.py 1.4 --no-build      # 复用 dist 里现成的产物
    python scripts/publish.py 1.4 --dry-run       # 构建安装包并生成清单，不上传

它做的事（顺序固定，因为后面的步骤依赖前面的产物）：
    1. 把版本号写进 wj5666619/version.py 的 APP_VERSION / APP_TITLE
    2. PyInstaller 打包（强制 --clean，否则会复用旧缓存打出旧代码）
    3. Inno Setup 打 setup.exe
    4. 算 setup 的 sha256（清单里给它，客户端下载后校验）
    5. 生成 dist/publish/version.json
    6. gh release create 上传 setup + version.json

为什么 download_url 写成带 tag 的地址而不是 latest：
    latest/download/ 要求每次发版的资产名都一样，而安装包名字里带版本号，
    名字变了旧链接就 404。所以清单里的下载地址用「具体 tag」，
    清单本身才用 latest/download/version.json（名字固定）。

不负责：不推送 git 提交。源码提交与发版是两件事，别混在一次操作里。
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from wj5666619.version import APP_EXE_NAME
DIST = os.path.join(ROOT, "dist")
PUBLISH = os.path.join(DIST, "publish")
REPO = "wj5666619/steam-profile-toolkit"
RELEASE_PAGE = f"https://github.com/{REPO}/releases"


# ------------------------------------------------------------------ 小工具 ----
def run(cmd, cwd=ROOT):
    """跑外部命令；失败就把退出码和命令原文一起报出来。"""
    print("  $", " ".join(str(c) for c in cmd))
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        sys.exit(f"!! 命令失败（退出码 {r.returncode}）：{' '.join(str(c) for c in cmd)}")


def find_iscc():
    """定位 ISCC.exe：先用户目录（winget --scope user），再 Program Files。"""
    cands = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Inno Setup 6", "ISCC.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Inno Setup 6", "ISCC.exe"),
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
    ]
    for p in cands:
        if os.path.isfile(p):
            return p
    sys.exit("!! 找不到 ISCC.exe，请先安装 Inno Setup 6（winget install JRSoftware.InnoSetup）")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def version_tuple(v):
    """'1.1' → '1.1.0.0'（Windows 文件属性要四段）。"""
    parts = [int(x) for x in re.findall(r"\d+", v)][:4]
    while len(parts) < 4:
        parts.append(0)
    return ".".join(str(x) for x in parts)


# ------------------------------------------------------------------ 各阶段 ----
def write_version(v):
    """把版本号写进 version.py —— 全项目唯一的版本来源。"""
    p = os.path.join(ROOT, "wj5666619", "version.py")
    s = open(p, encoding="utf-8").read()
    s2 = re.sub(r'^APP_TITLE = ".*?"$', f'APP_TITLE = "SteamCanvas · Steam 主页美化工具箱  v{v}"', s, flags=re.M)
    s2 = re.sub(r'^APP_VERSION = ".*?"$', f'APP_VERSION = "{v}"', s2, flags=re.M)
    if s2 == s:
        print(f"  版本号已是 {v}，跳过")
    else:
        open(p, "w", encoding="utf-8").write(s2)
        print(f"  已更新 wj5666619/version.py → {v}")


def build_exe():
    print("[2/6] PyInstaller 打包（--clean，不复用缓存）")
    run([sys.executable, "-m", "PyInstaller", "wj5666619.spec",
         "--noconfirm", "--clean", "--distpath", "dist", "--workpath", "build/pyi"])


def build_setup(v):
    print("[3/6] Inno Setup 打包安装包")
    iscc = find_iscc()
    run([iscc,
         f"/DMyAppVersion={v}",
         f"/DMyAppVersionTuple={version_tuple(v)}",
         os.path.join(ROOT, "installer", "wj5666619.iss")])
    setup = os.path.join(DIST, f"{APP_EXE_NAME}-{v}-setup.exe")
    if not os.path.isfile(setup):
        sys.exit(f"!! 没找到安装包：{setup}")
    return setup


def write_manifest(v, setup, notes):
    print("[4/6] 计算 sha256")
    digest = sha256_of(setup)
    size = os.path.getsize(setup)
    print(f"  {os.path.basename(setup)}  {size / 1048576:.1f} MB  sha256={digest[:16]}…")

    tag = f"v{v}"
    manifest = {
        "version": v,
        "date": time.strftime("%Y-%m-%d"),
        "download_url": f"https://github.com/{REPO}/releases/download/{tag}/{os.path.basename(setup)}",
        "sha256": digest,
        "size": size,
        # 明确告诉客户端「下载物是 Inno 安装包」：1.1 起按这个字段走静默安装，
        # 而不是把安装包改名顶替 exe（那正是 1.0→1.1 更新失败的原因）。
        "kind": "inno",
        "changelog": [notes] if notes else [],
        "release_page": RELEASE_PAGE,
    }
    os.makedirs(PUBLISH, exist_ok=True)
    out = os.path.join(PUBLISH, "version.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    # 仓库根再存一份：老版本客户端的配置里可能还是 raw.githubusercontent 地址，
    # 仓库里没有这个文件它们就永远读不到新版（manifest._migrate 只是兜底）。
    with open(os.path.join(ROOT, "version.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"  清单已写入 {os.path.relpath(out, ROOT)} 与 version.json（仓库根）")
    return out, tag


def publish(tag, setup, manifest, v, notes):
    print("[5/6] 检查 gh 登录状态")
    who = subprocess.run(["gh", "api", "user", "-q", ".login"],
                         capture_output=True, text=True)
    if who.returncode != 0:
        sys.exit("!! gh 未登录，先执行 gh auth login")
    print("  已登录：", who.stdout.strip())

    print("[6/6] 创建 Release 并上传（这一步会真的发出去）")
    run(["gh", "release", "create", tag,
         setup, manifest,
         "--repo", REPO,
         "--title", f"SteamCanvas {v}",
         "--notes", notes or f"SteamCanvas {v}"])


def main():
    ap = argparse.ArgumentParser(description="wj5666619 发版")
    ap.add_argument("version", help="版本号，如 1.4")
    ap.add_argument("--notes", default="", help="这一版的更新说明（一行）")
    ap.add_argument("--no-build", action="store_true", help="跳过打包，复用 dist 里现成的产物")
    ap.add_argument("--dry-run", action="store_true", help="构建安装包并生成清单，不上传")
    args = ap.parse_args()

    v = args.version.strip().lstrip("vV")
    if not re.fullmatch(r"\d+(\.\d+)*", v):
        sys.exit(f"!! 版本号格式不对：{args.version}")

    print(f"[1/6] 版本号 → {v}（打包器：PyInstaller）")
    write_version(v)

    if args.no_build:
        print("[2/6] 跳过打包")
        print("[3/6] 跳过安装包")
        setup = os.path.join(DIST, f"{APP_EXE_NAME}-{v}-setup.exe")
        if not os.path.isfile(setup):
            sys.exit(f"!! --no-build 但安装包不存在：{setup}")
    else:
        build_exe()
        setup = build_setup(v)

    manifest, tag = write_manifest(v, setup, args.notes)

    if args.dry_run:
        print("\n--dry-run：未上传。清单内容如下：")
        print(open(manifest, encoding="utf-8").read())
        print(f"\n确认无误后去掉 --dry-run 重跑，会上传 {os.path.basename(setup)} 和 version.json 到 {tag}")
        return

    publish(tag, setup, manifest, v, args.notes)
    print(f"\n发版完成：{RELEASE_PAGE}/tag/{tag}")
    print("提示：客户端下次启动会请求 releases/latest/download/version.json，")
    print("      若刚发布不到一分钟，可能还是旧清单，属正常缓存延迟。")


if __name__ == "__main__":
    main()
