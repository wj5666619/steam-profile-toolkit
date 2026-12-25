"""几何与取景的性质测试：锁住"预览与输出共用同一份数学"这条不变量。

这些断言只依赖几何层自身，不依赖旧实现，可在拆分后独立运行。
用法: python -m pytest tests -q   或直接 python tests/test_geometry.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.media.geometry import (
    QUINT_COUNT, QUINT_DEFAULT_VIEW, QUINT_GAP, QUINT_W,
    calc_specs, crop_box, is_repeating, quint_normalize_view, quint_segments,
    source_size,
)


def test_default_view():
    assert quint_normalize_view(None) == QUINT_DEFAULT_VIEW
    assert quint_normalize_view("bad") == QUINT_DEFAULT_VIEW
    assert len(quint_normalize_view((0.1, 0.2, 2.0, 45))) == 4


def test_view_zoom_is_clamped():
    # 缩放必须落在合法区间，否则舞台会出现不可预期的空白
    _, _, zoom, _ = quint_normalize_view((0, 0, 999, 0))
    assert zoom > 0
    _, _, zoom2, _ = quint_normalize_view((0, 0, -5, 0))
    assert zoom2 > 0


def test_segments_cover_canvas():
    segs = quint_segments()
    assert len(segs) == QUINT_COUNT
    # 5 段宽度 + 4 个黑缝应恰好铺满画布宽度
    total = sum(w for _, _, w, _ in segs) + QUINT_GAP * (QUINT_COUNT - 1)
    assert total == QUINT_W
    # 段与段之间不重叠
    for (x1, _, w1, _), (x2, _, _, _) in zip(segs, segs[1:]):
        assert x2 >= x1 + w1


def test_segments_scale():
    half = quint_segments(0.5)
    full = quint_segments(1.0)
    assert len(half) == len(full)
    assert all(hw <= fw for (_, _, hw, _), (_, _, fw, _) in zip(half, full))


def test_repeating_detection():
    # 仅 512×512 视为可平铺的重复纹理（Steam 的约定）
    assert is_repeating(512, 512)
    assert not is_repeating(1024, 512)
    assert not is_repeating(1920, 1080)


def test_source_size_matches_repeat_flag():
    assert source_size(512, 512, True) != (512, 512)
    assert source_size(1001, 449, False) == (1001, 449)


def test_crop_box_inside_and_outside():
    assert crop_box(1920, 1080, 100, 100, 300, 200) is not None
    # 完全越界的框应被判定为无效，而不是产出一张空图
    assert crop_box(1920, 1080, 5000, 5000, 300, 200) is None


def test_calc_specs_shapes():
    specs = calc_specs(1920, 1080)
    assert isinstance(specs, (list, tuple)) and len(specs) > 0


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"OK   {name}")
            except AssertionError as e:
                failed += 1
                print(f"FAIL {name}: {e}")
    print(f"\n{'全部通过' if not failed else str(failed) + ' 项失败'}")
    sys.exit(1 if failed else 0)
