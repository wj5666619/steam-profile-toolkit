"""Pure, seekable effect clocks shared by preview, export and timeline.

All input positions are fractions of one complete work. Source media keep
their own timestamp sequences. Only generated tracks use fitted periods.
"""
from dataclasses import dataclass
from math import ceil, sin, tau
from random import Random

from .effects import EFFECTS


def loop_cycles(total, period):
    """Prefer the slower speed when two whole repeat counts are equally close."""
    return max(1, ceil(total / max(.05, period) - .5))


def _smooth(value):
    u = min(1., max(0., value))
    return u*u*(3-2*u)


@dataclass(frozen=True, slots=True)
class Sample:
    phase: float
    envelope: float = 1.

    @property
    def angle(self):
        return tau * self.phase

    @property
    def oscillation(self):
        """Smooth signed excursion from the neutral position."""
        return sin(self.angle)

    @property
    def ping_pong(self):
        """Linear forward/backward progress, 0 to 1 to 0."""
        return 1 - abs(2*self.phase - 1)

    def random_step(self, seed, steps, quiet=0.):
        """Repeatable random stream; optionally rest around the seam."""
        if self.phase < quiet or self.phase >= 1-quiet:
            return None
        return Random(seed + 7919 * int(self.phase * steps))

    def particles(self, count, seed=42):
        """Stable size, lifetime progress and horizontal origin for each particle."""
        rng = Random(seed)
        for _ in range(count):
            yield rng.randint(2,7), (rng.random()+self.phase) % 1., rng.random()


@dataclass(frozen=True, slots=True)
class Track:
    total: float
    cycles: float = 0
    delay: float = 0.
    duration: float = 0.

    @property
    def period(self):
        return self.total/self.cycles if self.cycles else self.duration or self.total

    def at(self, position):
        t = float(position) % 1.
        if self.cycles:
            return Sample((t*self.cycles) % 1.)
        if not self.duration:
            return Sample(0.)
        elapsed = t*self.total
        progress = (elapsed-self.delay)/self.duration
        tail = min(.1*self.total, .16, self.duration)
        strength = _smooth(progress) * _smooth((self.total-elapsed)/tail)
        return Sample(min(1.,max(0.,progress)), strength)


def is_particle(key):
    return EFFECTS.get(key,{}).get("timing") == "particles"


def effect_seconds(effect):
    """Requested time before fitting, used to size projects without a clip."""
    spec = EFFECTS.get(effect.get("type"))
    if not spec or spec["timing"] == "static":
        return 0.
    params = effect.get("params") or {}
    if spec["timing"] == "envelope":
        return (float(params.get("delay",0))+float(params.get("duration",20)))/100
    return max(.05,float(params.get("speed",spec["default"]["speed"])))


def effect_track(effect, total):
    spec = EFFECTS[effect["type"]]
    if spec["timing"] == "static":
        return Track(total)
    if spec["timing"] == "envelope":
        p = effect.get("params") or {}
        return Track(total, delay=max(0.,float(p.get("delay",0)))*total/100,
                     duration=max(1.,float(p.get("duration",20)))*total/100)
    period = effect_seconds(effect)
    if effect.get("fit_loop", True) is False:
        return Track(total, total / period)
    return Track(total, loop_cycles(total, period))


def effect_finish_seconds(doc):
    """所有可见图层的特效里，最大的「完成一次需要的时间」（秒）。没有特效返回 0。"""
    best = 0.0
    for l in doc.get("layers", []):
        if not l.get("visible", True):
            continue
        for e in l.get("effects") or []:
            best = max(best, effect_seconds(e))
    return best


def timing_layer(doc):
    """Visible replacement clips take precedence over baked animated decorations."""
    clips = [l for l in doc["layers"] if l.get("visible",True) and l.get("gif")]
    return max(clips, key=lambda l:(bool(l.get("slot")),sum(l["gif"]),len(l["gif"])), default=None)


def effective_seconds(doc):
    """An automatic loop uses the longest replacement clip at its native speed."""
    if doc.get("duration_mode") == "manual":
        return float(doc["seconds"])
    clip = timing_layer(doc)
    if clip:
        return max(0.02, min(20.0, sum(clip["gif"])/1000))
    return min(20.0, max(effect_finish_seconds(doc), 2.0))


def effective_fps(doc):
    clip = timing_layer(doc)
    if not clip:
        return int(doc.get("fps",25))
    delays = clip["gif"]
    return max(5,min(60,round(len(delays)*1000/sum(delays))))


def loop_document(doc, modes):
    """Virtual return frames exist only during preview and export, never in the package."""
    if not modes:
        return doc
    layers = []
    for original in doc["layers"]:
        item = original
        mode = modes.get(original["asset"])
        delays = original["gif"]
        if mode and original["slot"] and len(delays)>1:
            extra = delays[-2:0:-1] if mode=="reverse" else [40]*5
            if sum(delays)+sum(extra) <= 20000:
                item = dict(original,gif=delays+extra,_source_count=len(delays),_return=mode)
        layers.append(item)
    return dict(doc,layers=layers)


def clip_frame(delays, position, total):
    """Frame index from source timestamps. Keep media independent of fitted tracks."""
    elapsed = round(position*total*1000,6) % sum(delays)
    for i, delay in enumerate(delays):
        if elapsed < delay:
            return i
        elapsed -= delay
    return len(delays)-1


def animation_schedule(doc, seconds, fps, animated_frame=False):
    """Frame starts and delays in integer milliseconds, rounded on the GIF clock."""
    from itertools import accumulate

    end = max(20, round(seconds * 100) * 10)
    master = timing_layer(doc)
    clips = [l for l in doc["layers"] if l["visible"] and l["gif"]]
    # Quantize display delays to the GIF clock, but sample on the original
    # boundary. Eg. 133 ms displayed at 130 ms must still show the third frame.
    points = {0: 0, end: end}

    def insert(ms):
        tick = round(ms / 10) * 10
        if 0 < tick < end and all(tick+k not in points for k in (-10,0,10)):
            points[tick] = ms

    for clip in sorted(clips,key=lambda l:l is not master):
        delays = clip["gif"]
        period = sum(delays)
        for base in range(0,end,period):
            for offset in accumulate(delays,initial=0):
                if base+offset >= end:
                    break
                insert(base+offset)
    if animated_frame or not clips or effect_finish_seconds(doc):
        if animated_frame or clips:
            fps = max(25,fps)
        count = max(1,round(min(50,fps)*seconds))
        for i in range(count):
            insert(round(i * end / (10 * count)) * 10)
    ticks = sorted(points)
    return [(points[a]/(seconds*1000),b-a) for a,b in zip(ticks,ticks[1:])]
