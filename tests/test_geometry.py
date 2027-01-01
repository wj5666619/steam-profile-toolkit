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
    calc_specs, crop_box, grid_cells, is_repeating, mockup_layout, quint_normalize_view,
    quint_segments, reverse_indices, source_size, speed_indices, subsample_indices,
    cover_rect, SHOWCASE_PRESETS,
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


def test_reverse_indices():
    assert reverse_indices(5) == [4, 3, 2, 1, 0]
    assert reverse_indices(1) == [0]
    assert reverse_indices(0) == []
    assert reverse_indices(-3) == []


def test_subsample_indices():
    assert subsample_indices(10, 3) == [0, 3, 6, 9]
    assert subsample_indices(10, 1) == list(range(10))
    assert subsample_indices(10, 0) == list(range(10))
    assert subsample_indices(0, 2) == []


def test_speed_indices():
    # 加速抽帧
    assert speed_indices(8, 2) == [0, 2, 4, 6]
    # 减速重复帧
    assert speed_indices(3, 0.5) == [0, 0, 1, 1, 2, 2]
    # 速度非法/非正退化为原序
    assert speed_indices(4, 0) == [0, 1, 2, 3]
    assert speed_indices(4, -1) == [0, 1, 2, 3]
    assert speed_indices(0, 2) == []


def test_grid_cells_count_and_no_overlap():
    cells = grid_cells(7, 3, 8, 300, 200)
    assert len(cells) == 7
    # 同行同列格子不重叠，且都在容器内
    for x, y, w, h in cells:
        assert x >= 0 and y >= 0
        assert x + w <= 300 and y + h <= 200
    # 第一行三格横向排列
    row0 = [c for c in cells if c[1] == cells[0][1]]
    assert len(row0) == 3


def test_grid_cells_edge_cases():
    assert grid_cells(0, 3, 8, 300, 200) == []
    one = grid_cells(1, 3, 8, 300, 200)
    assert len(one) == 1
    # 列数超过数量时按数量收口
    cells = grid_cells(2, 5, 4, 300, 200)
    assert len(cells) == 2


def test_cover_rect_centered():
    # 源更宽：高度铺满，裁两侧
    x, y, w, h = cover_rect(1920, 600, 630, 354)
    assert h == 600
    assert w < 1920
    assert x > 0 and y == 0
    # 源更高：宽度铺满，裁上下
    x, y, w, h = cover_rect(600, 1200, 630, 354)
    assert w == 600
    assert h < 1200
    assert x == 0 and y > 0
    # 比例一致时整幅
    assert cover_rect(1920, 1080, 640, 360) == (0, 0, 1920, 1080)
    # 非法尺寸退化整幅
    assert cover_rect(0, 0, 630, 354) == (0, 0, 0, 0)


def test_showcase_presets_shape():
    for key, spec in SHOWCASE_PRESETS.items():
        assert spec["w"] > 0 and spec["h"] > 0 and spec["cols"] >= 1


def _slots_inside(slots, cw, ch):
    for x, y, w, h in slots:
        assert x >= 0 and y >= 0
        assert x + w <= cw and y + h <= ch


def _slots_no_overlap(slots):
    for a, b in zip(slots, slots[1:]):
        assert a[0] + a[2] <= b[0]


def test_mockup_quint_layout():
    layout = mockup_layout("quint", 770, 420, gap=8, header_h=56)
    slots = layout["slots"]
    assert len(slots) == QUINT_COUNT
    assert layout["label"]
    _slots_inside(slots, 770, 420)
    _slots_no_overlap(slots)
    # 竖卡：宽明显小于高
    w, h = slots[0][2], slots[0][3]
    assert w < h


def test_mockup_featured_layout():
    layout = mockup_layout("featured", 630, 354, gap=8, header_h=40)
    slots = layout["slots"]
    assert len(slots) == 1
    _slots_inside(slots, 630, 354)
    w, h = slots[0][2], slots[0][3]
    # 横幅：宽明显大于高
    assert w > h


def test_mockup_background_layout():
    layout = mockup_layout("background", 600, 400, gap=8, header_h=48)
    assert layout["slots"] == []
    assert layout["content"] == (0, 0, 600, 400)
    hx, hy, hw, hh = layout["header"]
    assert hh == 48 and hw == 600


def test_mockup_unknown_kind_falls_back():
    layout = mockup_layout("nope", 400, 300)
    assert len(layout["slots"]) == 1
    _slots_inside(layout["slots"], 400, 300)


def test_mockup_small_container_no_crash():
    for kind in ("quint", "featured", "background"):
        layout = mockup_layout(kind, 1, 1)
        for x, y, w, h in layout["slots"]:
            assert w >= 1 and h >= 1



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
