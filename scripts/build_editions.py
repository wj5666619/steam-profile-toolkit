"""Build the public portable EXE by default. No publishing or website changes."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

from publish import find_iscc, version_tuple
from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wj5666619.version import APP_VERSION, APP_EXE_NAME


def package(stage, author, installer=False):
    name = APP_EXE_NAME + "-author" if author else APP_EXE_NAME
    edition = "author" if author else "public"
    dist = stage / "dist"
    exe = dist / (name + ".exe")
    arc = CArchiveReader(str(exe))
    modules = arc.open_embedded_archive("PYZ.pyz").toc
    for module in ("wj5666619.media.image.border_design", "wj5666619.ui.widgets.artwork_panel",
                   "wj5666619.ui.widgets.author_tools"):
        if (module in modules) != author:
            raise RuntimeError(f"{edition}: unexpected inclusion or exclusion of {module}")
    skin = "data/resource/workshop-skin.js"
    if arc.extract(os.path.normpath(skin)) != (ROOT / skin).read_bytes():
        raise RuntimeError("Workshop skin mismatch")
    manager = "data/resource/extension/wj5666619-manager/manager.js"
    if arc.extract(os.path.normpath(manager)) != (ROOT / manager).read_bytes():
        raise RuntimeError("Workshop manager mismatch")
    # Test with a disposable copy of the runtime resources only.
    shutil.copytree(ROOT / "data", dist / "data", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("workshop-skin.js", "wj5666619-manager", "settings.json", "update.json", "update"))
    subprocess.run([str(exe), "--selftest-env", "--check-cutout"], cwd=dist,
                   check=True, timeout=150, creationflags=subprocess.CREATE_NO_WINDOW)
    report = (dist / "_selftest.txt").read_text(encoding="utf8")
    for expected in ("edition: " + edition, "ffmpeg external: True", "templates: OK",
                     "cutout: OK", "workshop skin: True", "workshop manager: True", "child environment isolated: True"):
        if expected not in report:
            raise RuntimeError(report)
    print(edition, "self-test OK", flush=True)
    out = ROOT.parent / ("作者版" if author else "公开版")
    out.mkdir(exist_ok=True)
    if not installer:
        shutil.copytree(dist / "data", out / "data", dirs_exist_ok=True)
        shutil.copy2(ROOT / "LICENSE", out / "LICENSE")
        shutil.copytree(ROOT / "licenses", out / "licenses", dirs_exist_ok=True)
        shutil.copy2(exe, out / exe.name)
        print(out / exe.name, flush=True)
        return
    cmd = [find_iscc(), "/Qp", f"/DBinaryDir={dist}", f"/O{out}",
           f"/DMyAppVersion={APP_VERSION}", f"/DMyAppVersionTuple={version_tuple(APP_VERSION)}"]
    if author:
        cmd.append("/DAuthorEdition")
    subprocess.run(cmd + ["installer/wj5666619.iss"], cwd=ROOT, check=True)
    print(out / f"{name}-{APP_VERSION}-setup.exe")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", action="store_true", help="Create an installer instead of portable files")
    args = parser.parse_args()
    author = False
    with tempfile.TemporaryDirectory(prefix="wj5666619-build-") as folder:
        stage = Path(folder)
        subprocess.run([sys.executable, "-B", "-m", "PyInstaller", "--clean", "--noconfirm",
                        "--workpath", str(stage / "work"), "--distpath", str(stage / "dist"),
                        "wj5666619.spec"] + (["--", "--author"] if author else []),
                       cwd=ROOT, check=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                                            PYINSTALLER_CONFIG_DIR=str(stage / "config")))
        package(stage, author, args.installer)
