"""组装发布目录：把 exe 与 data/ 摆成"能双击就跑"的样子。

不负责：不编译（先跑 PyInstaller）、不压缩、不改动源 `data/`。
调用方：人（发版前手工执行一次）

为什么需要它：程序是 onefile + 外置 data，exe 单独存在时能启动、但导出视频会
失败（找不到 ffmpeg 就退回系统 PATH）。报错发生在用户第一次点"开始裁切"时，
离发版已经过去很久，排查成本高。这里把"必须同级的文件"校验一遍，让问题在
发版机上暴露。

用法：先完成主程序编译，再跑 `python scripts/build_release.py`。
"""

import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from wj5666619.version import APP_EXE_NAME

SRC_EXE = os.path.join(ROOT, "dist", APP_EXE_NAME + ".exe")
SRC_DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "dist", "release", APP_EXE_NAME)

# 属于用户数据、绝不能进发布包的（发出去会覆盖别人的主题偏好 / 更新源设置）
EXCLUDE_DATA = {
    os.path.join("settings.json"),
    os.path.join("update.json"),
    os.path.join("version.example.json"),
    os.path.join("update"),          # 下载暂存目录
}

# 发布包必须有、缺了就算失败的
REQUIRED = [
    ("exe", os.path.join(APP_EXE_NAME + ".exe")),
    ("ffmpeg", os.path.join("data", "bin", "ffmpeg.exe")),
    ("icon", os.path.join("data", "resource", "app.png")),
    ("templates", os.path.join("data", "template", "text template.json")),
    ("template_lib", os.path.join("data", "template", "Neko_tpl")),
]


def copy_data():
    """复制 data/，跳过用户数据。保留目录结构，便于用户直接替换单个文件。"""
    for base, dirs, files in os.walk(SRC_DATA):
        rel_base = os.path.relpath(base, SRC_DATA)
        if rel_base == ".":
            rel_base = ""
        # 跳过被排除的子目录
        dirs[:] = [d for d in dirs
                   if os.path.normcase(os.path.join(rel_base, d)) not in
                   {os.path.normcase(p) for p in EXCLUDE_DATA}]
        # 保留空目录结构（如 Neko_tpl 模板库，运行时也会自建）
        out_base = os.path.join(OUT, "data", rel_base) if rel_base else os.path.join(OUT, "data")
        os.makedirs(out_base, exist_ok=True)
        for f in files:
            rel = os.path.join(rel_base, f) if rel_base else f
            if os.path.normcase(rel) in {os.path.normcase(p) for p in EXCLUDE_DATA}:
                continue
            dst = os.path.join(OUT, "data", rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(base, f), dst)


def human(n):
    return "%.1f MB" % (n / 1048576)


def main():
    if not os.path.isfile(SRC_EXE):
        sys.exit("找不到 dist/" + APP_EXE_NAME + ".exe，先跑 PyInstaller")

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)          # 只删自己上次产出的发布目录
    os.makedirs(OUT)

    shutil.copy2(SRC_EXE, os.path.join(OUT, APP_EXE_NAME + ".exe"))
    copy_data()

    print("发布目录:", OUT)
    bad = []
    for label, rel in REQUIRED:
        p = os.path.join(OUT, rel)
        if os.path.isdir(p):
            count = sum(1 for _, _, fs in os.walk(p) for f in fs)
            print("  OK      %-10s %-42s %d 个文件" % (label, rel, count))
        elif os.path.isfile(p):
            print("  OK      %-10s %-42s %s" % (label, rel, human(os.path.getsize(p))))
        else:
            bad.append(label)
            print("  MISSING %-10s %s" % (label, rel))

    total = sum(os.path.getsize(os.path.join(b, f))
                for b, _, fs in os.walk(OUT) for f in fs)
    print("总体积: %s" % human(total))

    if bad:
        sys.exit("缺少 %s —— 发布包不完整" % ", ".join(bad))
    print("完整。把整个 dist/release/%s/ 目录压缩后分发即可，"
          "用户解压后双击 %s.exe。" % (APP_EXE_NAME, APP_EXE_NAME))


if __name__ == "__main__":
    main()
