"""自研二进制差分补丁重建（非 bsdiff）。

补丁包目录约定：
  plan.json   ``base_sha256`` / ``target_sha256`` / ``size`` / ``blocks``
  exe.delta   改动块按顺序拼接；每块前 RECORD `<II`(offset, size) 记录头
  files/      字面量块内容（块上限 1MB，避免单块过大）

重建时未覆盖的字节来自旧 exe，覆盖部分来自补丁块；重建后校验大小与
target_sha256，不符即回退，不破坏已有产物。

协议格式为本地最小约定，发版侧生成器对齐前，仅用于离线自测。
不负责：下载补丁、验签、替换进程；不出现 Qt。
"""
import hashlib
import json
import os
import struct

RECORD = struct.Struct("<II")   # offset, size（均为无符号 32 位）
MAX_BLOCK = 1024 * 1024


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def load_plan(plan_path):
    """读 plan.json 并做基本字段校验；非法抛 ValueError。"""
    with open(plan_path, "r", encoding="utf-8") as f:
        plan = json.load(f)
    if not isinstance(plan, dict):
        raise ValueError("补丁清单不是 JSON 对象")
    if not isinstance(plan.get("blocks"), list) or not plan["blocks"]:
        raise ValueError("补丁块清单为空")
    size = plan.get("size")
    if not isinstance(size, int) or size <= 0:
        raise ValueError("补丁目标体积无效")
    for block in plan["blocks"]:
        if not isinstance(block, dict):
            raise ValueError("补丁块无效")
        if not isinstance(block.get("offset"), int) or not isinstance(
                block.get("size"), int):
            raise ValueError("补丁块 offset/size 无效")
        if block["size"] <= 0 or block["size"] > MAX_BLOCK:
            raise ValueError("补丁块体积越界")
    return plan


def rebuild(base_path, plan, delta_dir, target_path):
    """按 plan 把补丁重建到 target_path；返回 True 表示校验通过。

    base 为旧 exe；补丁块从 delta_dir 下的 files/ 读取。重建后字节数与
    target_sha256 任一不符都抛 ValueError，不写出半成品。
    """
    with open(base_path, "rb") as f:
        target = bytearray(f.read())
    if len(target) > plan["size"]:
        raise ValueError("旧文件体积已超过补丁目标体积")

    for block in plan["blocks"]:
        offset, size = block["offset"], block["size"]
        src = os.path.join(delta_dir, "files", block["source"])
        with open(src, "rb") as f:
            data = f.read()
        if len(data) != size:
            raise ValueError("补丁块体积与清单不符")
        if offset + size > len(target):
            target.extend(b"\0" * (offset + size - len(target)))
        target[offset:offset + size] = data

    if len(target) != plan["size"]:
        raise ValueError("重建后体积与清单不符")
    digest = _sha256_bytes(bytes(target))
    if digest != str(plan.get("target_sha256") or ""):
        raise ValueError("重建后哈希与清单不符，补丁可能损坏")

    with open(target_path, "wb") as f:
        f.write(bytes(target))
    return True
