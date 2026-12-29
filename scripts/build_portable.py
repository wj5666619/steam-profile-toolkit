"""组装 Release 产物：裸 exe 改名 + 便携 zip + version.json 清单。

前置：先跑 `python -m PyInstaller wj5666619.spec --noconfirm --clean`
      与 `python scripts/build_release.py`，产出 `dist/release/<APP_EXE_NAME>/`。

本脚本不打包、不发网，只做产物落地与清单生成：
  - 裸 exe（自动更新下载物）：`dist/SteamCanvas-<ver>.exe`
  - 便携包：`dist/SteamCanvas-<ver>-portable.zip`（顶层目录 `SteamCanvas/`，内含 SteamCanvas.exe + data/）
  - 清单：`dist/publish/version.json`（kind=exe，双源 download_url）

用法：
    python scripts/build_portable.py --notes "换展柜：作品可直接挂到工坊展柜"
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wj5666619.version import APP_EXE_NAME, APP_VERSION

DIST = ROOT / "dist"
RELEASE_DIR = DIST / "release" / APP_EXE_NAME
REPO = "wj5666619/steam-profile-toolkit"
RELEASE_PAGE = f"https://github.com/{REPO}/releases"

# 与 build_release.py 保持一致：用户数据绝不进便携包
EXCLUDE_DATA = {"settings.json", "update.json", "version.example.json", "update"}
# 便携包内顶层目录名（内部 Python 包名保留，对外解压目录与 exe 名用 SteamCanvas）
PACKAGE_DIR = "SteamCanvas"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def stage_portable(version: str) -> Path:
    """把 release 目录复制成便携包布局，返回 zip 待打包目录。"""
    stage = DIST / f"SteamCanvas-{version}-portable"
    if stage.exists():
        shutil.rmtree(stage)
    inner = stage / PACKAGE_DIR
    inner.mkdir(parents=True)

    src_exe = RELEASE_DIR / f"{APP_EXE_NAME}.exe"
    if not src_exe.is_file():
        sys.exit(f"!! 找不到 {src_exe}，先跑 PyInstaller 与 build_release.py")
    shutil.copy2(src_exe, inner / f"{APP_EXE_NAME}.exe")

    src_data = RELEASE_DIR / "data"
    if src_data.is_dir():
        for base, dirs, files in os.walk(src_data):
            rel_base = os.path.relpath(base, src_data)
            dirs[:] = [d for d in dirs
                       if os.path.normcase(os.path.join(rel_base, d))
                       not in {os.path.normcase(p) for p in EXCLUDE_DATA}]
            for f in files:
                rel = os.path.join(rel_base, f) if rel_base != "." else f
                if os.path.normcase(rel) in {os.path.normcase(p) for p in EXCLUDE_DATA}:
                    continue
                dst = inner / "data" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(os.path.join(base, f), dst)
    return stage


def make_zip(stage: Path, version: str) -> Path:
    zip_path = DIST / f"SteamCanvas-{version}-portable.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file in stage.rglob("*"):
            if file.is_file():
                zf.write(file, file.relative_to(stage))
    return zip_path


def write_manifest(version: str, exe: Path, notes: list) -> Path:
    digest = sha256_of(exe)
    size = exe.stat().st_size
    tag = f"v{version}"
    manifest = {
        "version": version,
        "date": time.strftime("%Y-%m-%d"),
        "download_url": f"https://github.com/{REPO}/releases/download/{tag}/{exe.name}",
        "github_download_url": f"https://github.com/{REPO}/releases/download/{tag}/{exe.name}",
        "sha256": digest,
        "size": size,
        "kind": "exe",
        "changelog": notes,
        "release_page": RELEASE_PAGE,
    }
    publish = DIST / "publish"
    publish.mkdir(parents=True, exist_ok=True)
    body = json.dumps(manifest, ensure_ascii=False, indent=2)
    out = publish / "version.json"
    out.write_text(body, encoding="utf-8")
    # main 分支根 version.json 是 Release 资产不可用时的更新兜底源
    # （RAW_MAIN_CHECK_URL），必须与本次清单一致，否则兜底号滞后。
    (ROOT / "version.json").write_text(body, encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", default=APP_VERSION, help="版本号（默认读 version.py）")
    ap.add_argument("--notes", nargs="*", default=[], help="本版 changelog 条目")
    args = ap.parse_args()
    version = args.version.strip().lstrip("vV")

    if not RELEASE_DIR.is_dir():
        sys.exit(f"!! 组装目录不存在：{RELEASE_DIR}，先跑 PyInstaller + build_release.py")

    stage = stage_portable(version)
    zip_path = make_zip(stage, version)

    exe_name = f"SteamCanvas-{version}.exe"
    staged_exe = DIST / exe_name
    shutil.copy2(RELEASE_DIR / f"{APP_EXE_NAME}.exe", staged_exe)

    manifest = write_manifest(version, staged_exe, args.notes)
    print(f"裸 exe : {staged_exe.name}  {staged_exe.stat().st_size/1048576:.1f} MB")
    print(f"便携包 : {zip_path.name}  {zip_path.stat().st_size/1048576:.1f} MB")
    print(f"清单   : {manifest}")
    print("产物就绪，用 scripts/release_upload.ps1 -Version", version, "上传。")


if __name__ == "__main__":
    main()
