"""Decode a silent video into the same portable animation used by GIF layers."""
import math
import subprocess
from PIL import Image
from wj5666619.common.proc import NW
from .locate import ffmpeg_path
from .probe import probe_media


def video_layer(path, budget=24000000):
    w, h, duration = probe_media(path)
    if not duration or duration > 20.05 or w*h > 16000000:
        raise ValueError("请选择时长可识别、20 秒以内且单帧不超过 1600 万像素的视频。")
    duration = min(duration,20)
    count = min(400, max(2, round(duration*15)))
    scale = min(1, math.sqrt(min(budget, 24000000)/(count*w*h)))
    width, height = int(w*scale), int(h*scale)
    if min(width, height) < 2:
        raise ValueError("模板剩余空间不足，请先移除部分素材。")
    rate = f"{count*1000}/{max(1,round(duration*1000))}"
    filters = (f"setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=1,"
               f"fps={rate},scale={width}:{height}:flags=lanczos")
    cmd = [ffmpeg_path(), "-v","error","-nostdin","-i",str(path),"-an","-vf",filters,
           "-frames:v",str(count),"-pix_fmt","rgba","-f","rawvideo","pipe:1"]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=60, **NW)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("视频解码超时，请缩短视频后重试。") from exc
    size = width*height*4
    n = len(result.stdout)//size
    if result.returncode or not n:
        raise ValueError("无法解码视频，请检查文件是否完整。")
    sprite = Image.new("RGBA",(width*n,height))
    times = [round(i*duration*1000/n) for i in range(n+1)]
    for i in range(n):
        frame = Image.frombytes("RGBA",(width,height),result.stdout[i*size:(i+1)*size])
        sprite.paste(frame,(width*i,0))
    return sprite,[max(1,b-a) for a,b in zip(times,times[1:])]
