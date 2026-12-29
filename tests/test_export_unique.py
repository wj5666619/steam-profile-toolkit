"""导出不覆盖命名的测试：单个文件、整套批量、ZIP 与各板块目标名推导。

用法: python -m pytest tests/test_export_unique.py -q
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.common.paths import indexed_name, unique_batch, unique_path
from wj5666619.jobs.crop_job import slice_filename
from wj5666619.media.geometry import QUINT_COUNT, calc_specs


def _touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb"):
        pass


def test_unique_path_keeps_original_when_free(tmp_path):
    target = tmp_path / "Artwork_Middle.png"
    assert unique_path(target) == str(target)


def test_unique_path_increments_suffix(tmp_path):
    target = tmp_path / "a.gif"
    _touch(target)
    assert unique_path(target) == str(tmp_path / "a_1.gif")
    _touch(tmp_path / "a_1.gif")
    assert unique_path(target) == str(tmp_path / "a_2.gif")


def test_indexed_name_inserts_before_extension():
    assert indexed_name("x/y/作品.gif", 0) == "x/y/作品.gif"
    assert indexed_name("x/y/作品.gif", 1) == "x/y/作品_1.gif"
    assert indexed_name("x/y/作品.tar.gif", 2) == "x/y/作品.tar_2.gif"


def test_unique_batch_shares_one_index(tmp_path):
    # 艺术展柜：只存在侧图，主图+侧图也必须共用 _1，不能一半原名一半 _1
    _touch(tmp_path / "作品_侧图.gif")

    def art_names(idx):
        stem = "作品" if idx == 0 else f"作品_{idx}"
        return [str(tmp_path / f"{stem}_{n}.gif") for n in ("主图", "侧图")]

    idx, paths = unique_batch(art_names)
    assert idx == 1
    assert [os.path.basename(p) for p in paths] == ["作品_1_主图.gif", "作品_1_侧图.gif"]
    assert not any(os.path.exists(p) for p in paths)


def test_crop_slice_names_and_zip(tmp_path):
    specs = calc_specs(1920, 1280)
    # 已有上一批的 right 切片，整套 4 张都要用 _1
    _touch(tmp_path / "Artwork_Right_Top.png")
    idx, paths = unique_batch(lambda i: [
        os.path.join(tmp_path, slice_filename(
            name, "PNG", "" if i == 0 else f"_{i}"))
        for _, name, *_ in specs
    ])
    assert idx == 1
    assert [os.path.basename(p) for p in paths] == [
        "Artwork_Middle_1.png", "Artwork_Right_Top_1.png",
        "Artwork_Featured_1.png", "Avatar_1.png",
    ]
    # 视频格式同样套用
    assert slice_filename("Artwork_Middle.png", "MP4", "_2") == "Artwork_Middle_2.mp4"
    # ZIP 已存在 → steam_slices_1.zip
    _touch(tmp_path / "steam_slices.zip")
    assert unique_path(tmp_path / "steam_slices.zip") == str(tmp_path / "steam_slices_1.zip")


def test_quint_prefix_index(tmp_path):
    _touch(tmp_path / "output_gif_part3.gif")

    def quint_names(i):
        p = "output_gif" if i == 0 else f"output_gif_{i}"
        return [os.path.join(tmp_path, f"{p}_part{n}.gif")
                for n in range(1, QUINT_COUNT + 1)]

    idx, paths = unique_batch(quint_names)
    assert idx == 1
    assert [os.path.basename(p) for p in paths] == [
        f"output_gif_1_part{n}.gif" for n in range(1, QUINT_COUNT + 1)]


def test_quint_package_zip(tmp_path):
    from wj5666619.media.image.quint import quint_package_zip
    paths = []
    for n in range(1, QUINT_COUNT + 1):
        p = tmp_path / f"out_part{n}.gif"
        p.write_bytes(b"GIF89a fake")
        paths.append(str(p))
    z = tmp_path / "out.zip"
    quint_package_zip(paths, str(z))
    with zipfile.ZipFile(z) as zf:
        names = zf.namelist()
    assert names == [f"out_part{n}.gif" for n in range(1, QUINT_COUNT + 1)]
