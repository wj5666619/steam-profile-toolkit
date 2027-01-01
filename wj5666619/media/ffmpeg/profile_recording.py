"""主页截图录制：CDP 帧序列合成 GIF 的编码参数与录制设置。

不负责：浏览器 CDP 截图；不碰 image 层。
调用方：jobs.profile_capture
"""
from dataclasses import dataclass


@dataclass
class Recording:
    """主页动图录制参数。

    seconds: 录制时长（秒）；width: 输出帧宽；fps: 帧率；optimize: 编码后
    是否再走 gifsicle 二次优化。
    """
    seconds: int = 9
    width: int = 960
    fps: int = 10
    optimize: bool = True


def gif_encode_args(frames_pattern, output, recording):
    """帧序列合成 GIF：统一调色板 + bayer 抖动 + 矩形差分编码。

    frames_pattern 为 image2 序号序列模式（如 ``frames/%04d.png``）。
    """
    vf = ("split[a][b];"
          "[a]palettegen=stats_mode=diff[p];"
          "[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle")
    return ["-framerate", str(max(1, recording.fps)), "-i", frames_pattern,
            "-vf", vf, "-an", "-y", output]
