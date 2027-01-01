"""媒体探测与单帧抽取。

不负责：不做批量抽帧编排。
调用方：jobs、ui.widgets"""

import io
import re
import subprocess

from PIL import Image

from wj5666619.common.proc import NW
from wj5666619.media.ffmpeg.locate import ffmpeg_path



def probe_media(path):
    """用 ffmpeg -i 探测宽高和时长（不依赖 ffprobe）。带超时防损坏文件卡死。"""
    try:
        p = subprocess.run([ffmpeg_path(), "-hide_banner", "-i", path],
                           capture_output=True, text=True, errors="replace",
                           timeout=25, **NW)
    except subprocess.TimeoutExpired as e:
        raise ValueError("探测媒体信息超时（文件可能损坏）") from e
    text = p.stderr or ""
    m = re.search(r"Video:.*?\b(\d{2,5})x(\d{2,5})\b", text)
    if not m:
        raise ValueError("无法识别媒体尺寸：" + text[-300:])
    w, h = int(m.group(1)), int(m.group(2))
    d = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    duration = 0.0
    if d:
        duration = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
    return w, h, duration




def extract_frame(path):
    """抽取第一帧作为预览图。带超时防损坏文件卡死。"""
    try:
        p = subprocess.run(
            [ffmpeg_path(), "-hide_banner", "-loglevel", "error", "-i", path,
             "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True, timeout=30, **NW,
        )
    except subprocess.TimeoutExpired as e:
        raise ValueError("抽取首帧超时（文件可能损坏）") from e
    if p.returncode != 0 or not p.stdout:
        raise ValueError("抽取首帧失败：" + p.stderr.decode("utf-8", "replace")[-300:])
    return Image.open(io.BytesIO(p.stdout)).convert("RGBA")
