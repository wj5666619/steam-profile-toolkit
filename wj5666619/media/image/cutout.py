"""Foreground masks in original image coordinates."""

import os

from PIL import Image

from wj5666619.common.paths import resource_path


# 抠图模型相对资源路径（外置大文件，随安装包分发，不进源码仓库）。
CUTOUT_MODEL_REL = "data/resource/birefnet-lite-768.onnx"


def cutout_model_path():
    """抠图模型的本地绝对路径。"""
    return resource_path(CUTOUT_MODEL_REL)


def cutout_model_available():
    """抠图模型是否就位：onnxruntime 可导入且模型文件存在。

    供自检与界面入口判断，避免运行到推理阶段才抛底层异常。
    """
    try:
        import onnxruntime  # noqa: F401
    except Exception:
        return False
    return os.path.isfile(cutout_model_path())


def _require_cutout_runtime():
    """前置检查依赖与模型，缺哪一项都给出可照着处理的中文提示。"""
    try:
        import onnxruntime  # noqa: F401
    except Exception as exc:
        raise RuntimeError(
            "缺少 onnxruntime 运行库，无法运行智能抠图。\n"
            "请在虚拟环境中执行：python -m pip install onnxruntime"
        ) from exc
    if not os.path.isfile(cutout_model_path()):
        raise RuntimeError(
            "缺少抠图模型 birefnet-lite-768.onnx。\n"
            "请将该文件放入程序目录的 data/resource/ 后再使用智能抠图。"
        )


def subject_mask(image, *, progress=None):
    import numpy as np
    import onnxruntime as ort

    _require_cutout_runtime()

    size = (768, 768)
    center = np.array([0.485, 0.456, 0.406], dtype=np.float32) * 255
    divisor = np.array([0.229, 0.224, 0.225], dtype=np.float32) * 255
    path = cutout_model_path()
    if progress:
        progress("加载模型")
    session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    if progress:
        progress("预处理图片")
    rgb = image.convert("RGB").resize(size, Image.Resampling.BILINEAR)
    pixels = (np.asarray(rgb, dtype=np.float32) - center) / divisor
    tensor = pixels.transpose(2, 0, 1)[None]
    if progress:
        progress("识别主体")
    alpha = session.run(None, {session.get_inputs()[0].name: tensor})[0][0, 0]
    if progress:
        progress("生成透明遮罩")
    alpha = 1 / (1 + np.exp(-np.clip(alpha, -80, 80)))
    if not np.isfinite(alpha).all() or alpha.max() < 0.1:
        raise ValueError("未识别到清晰主体，请尝试取色或手动擦除。")
    mask = Image.fromarray(np.rint(alpha.clip(0, 1) * 255).astype(np.uint8))
    return mask.resize(image.size, Image.Resampling.LANCZOS)


def color_mask(image, color, tolerance):
    import numpy as np

    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    rgb -= color
    distance = np.sqrt(np.einsum("ijk,ijk->ij", rgb, rgb))
    # Keep a narrow transition around the keyed color.
    alpha = np.clip((distance - tolerance * 4.42) / 12, 0, 1)
    return Image.fromarray((alpha * 255).astype(np.uint8))


def wand_mask(image, mask, point, tolerance):
    """Select four-connected visible pixels matching the sampled color."""
    import numpy as np

    x, y = point
    rgba = np.asarray(image)
    rgb = rgba[:, :, :3].astype(np.float32)
    rgb -= rgb[y, x].copy()
    match = np.einsum("ijk,ijk->ij", rgb, rgb) <= (tolerance * 4.42) ** 2
    match &= (rgba[:, :, 3] > 0) & (np.asarray(mask) > 0)
    if not match[y, x]:
        return Image.new("L", image.size)

    # Traverse horizontal runs instead of pushing every pixel onto the stack.
    rows = [bytearray(row) for row in match]
    result = np.zeros(match.shape, dtype=np.uint8)
    stack = [point]
    while stack:
        x, y = stack.pop()
        row = rows[y]
        if not row[x]:
            continue
        left = row.rfind(0, 0, x) + 1
        right = row.find(0, x)
        if right < 0:
            right = len(row)
        row[left:right] = bytes(right - left)
        result[y, left:right] = 255
        for neighbor in (y - 1, y + 1):
            if not 0 <= neighbor < len(rows):
                continue
            other = rows[neighbor]
            start = other.find(1, left, right)
            while start >= 0:
                stack.append((start, neighbor))
                end = other.find(0, start, right)
                if end < 0:
                    break
                start = other.find(1, end, right)
    return Image.fromarray(result)
