"""差分补丁重建离线测试：小二进制样本重建 + 损坏/非法分支。"""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.updater import delta


def _build(tmp, base_bytes, blocks):
    delta_dir = Path(tmp) / "pkg"
    files = delta_dir / "files"
    files.mkdir(parents=True)
    plan_blocks = []
    target = bytearray(base_bytes)
    for offset, size, content in blocks:
        (files / f"b{offset}.bin").write_bytes(content)
        plan_blocks.append({"offset": offset, "size": size, "source": f"b{offset}.bin"})
        target[offset:offset + size] = content
    plan = {
        "size": len(target),
        "target_sha256": hashlib.sha256(bytes(target)).hexdigest(),
        "blocks": plan_blocks,
    }
    (delta_dir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    base = Path(tmp) / "base.exe"
    base.write_bytes(base_bytes)
    return base, delta_dir, target


def test_rebuild_applies_blocks_and_hashes():
    with tempfile.TemporaryDirectory() as tmp:
        base = bytes(range(100))
        base_path, delta_dir, target = _build(
            tmp, base, [(0, 10, b"0123456789"), (50, 20, b"x" * 20)])
        out = Path(tmp) / "new.exe"
        assert delta.rebuild(str(base_path), delta.load_plan(delta_dir / "plan.json"),
                             str(delta_dir), str(out)) is True
        assert out.read_bytes() == bytes(target)


def test_corrupt_block_rejected():
    with tempfile.TemporaryDirectory() as tmp:
        base_path, delta_dir, _ = _build(tmp, bytes(range(100)),
                                         [(0, 10, b"0123456789")])
        # 篡改块内容，使哈希对不上
        (delta_dir / "files" / "b0.bin").write_bytes(b"9999999999")
        try:
            delta.rebuild(str(base_path), delta.load_plan(delta_dir / "plan.json"),
                          str(delta_dir), str(Path(tmp) / "new.exe"))
            raise AssertionError("损坏块应当拒绝")
        except ValueError:
            pass


def test_invalid_plan_rejected():
    with tempfile.TemporaryDirectory() as tmp:
        plan = Path(tmp) / "plan.json"
        plan.write_text(json.dumps({"size": 0, "blocks": []}))
        try:
            delta.load_plan(plan)
            raise AssertionError("非法 plan 应当拒绝")
        except ValueError:
            pass
