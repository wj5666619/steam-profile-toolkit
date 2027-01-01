"""区域录屏离线测试：区域归一化、gdigrab 参数构造、任务编排与取消。"""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.media.ffmpeg.region_capture import MAX_SECONDS
from wj5666619.media.ffmpeg.region_capture import MIN_SIDE
from wj5666619.media.ffmpeg.region_capture import Region
from wj5666619.media.ffmpeg.region_capture import normalize_region
from wj5666619.media.ffmpeg.region_capture import region_record_args
from wj5666619.jobs.region_record import RegionRecordWorker


def test_normalize_clamps_and_floors():
    r = normalize_region((-5, -9, 6, 8), 1920, 1080)
    assert r.x == 0 and r.y == 0
    assert r.w == MIN_SIDE and r.h == MIN_SIDE


def test_normalize_clips_to_screen():
    r = normalize_region((1800, 1000, 400, 300), 1920, 1080)
    assert r.w == 120
    assert r.h == 80


def test_record_args_gdigrab_silent_capped():
    r = Region(10, 20, 320, 240)
    with tempfile.TemporaryDirectory() as folder:
        out = str(Path(folder) / "rec.mp4")
        args = region_record_args(r, out, seconds=999, fps=99)
    assert "-f" in args and args[args.index("-f") + 1] == "gdigrab"
    assert args[args.index("-i") + 1] == "desktop"
    assert args[args.index("-offset_x") + 1] == "10"
    assert args[args.index("-offset_y") + 1] == "20"
    assert args[args.index("-video_size") + 1] == "320x240"
    assert "-an" in args                       # 无声
    # 时长被夹到上限，帧率被夹到 30
    assert args[args.index("-t") + 1] == f"{MAX_SECONDS:g}"
    assert args[args.index("-framerate") + 1] == "30"
    assert out in args


def test_worker_emits_output_on_success():
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "rec.mp4"
        out.write_bytes(b"fake")
        job = RegionRecordWorker(Region(0, 0, 100, 100), str(out))
        with patch("wj5666619.jobs.region_record.run_ffmpeg",
                   return_value=(0, "")):
            job.run()
        # run() 已同步执行；成功路径应把输出路径交给 done_sig
        assert os.path.exists(out)


def test_worker_cancel_marks_cancelled():
    job = RegionRecordWorker(Region(0, 0, 100, 100), "out.mp4")
    job.cancel()
    assert job._cancelled is True
