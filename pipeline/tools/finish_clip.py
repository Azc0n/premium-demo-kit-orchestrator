#!/usr/bin/env python3
"""
finish_clip.py - platform-independent finishing tool for the Telegram Premium
paywall clip remake.

Takes a constant-60 fps screen recording (video file or a directory of numbered
PNG/JPG frames) of a 402 pt-wide screen, keeps one 402x603 pt window of it,
composites the tap indicators of the old promo clips, downsamples to 780x1170
and encodes H.264 exactly like the delivery spec (60 fps, every frame a real
captured frame, yuv420p, bt709, no audio, optional bit-identical loop seam).

Subcommands
    finish   crop / overlay / scale / encode
    verify   check a finished clip (or a capture) and write a contact sheet
    taps     preview a taps.json over one still frame (for positioning)

Only Python 3 + numpy + Pillow are needed; ffmpeg/ffprobe must be on PATH or in
/opt/homebrew/bin (no drawtext filter is required - all drawing is done in
Python on decoded frames).  See README.md next to this file.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# --------------------------------------------------------------------------
# Delivery spec
# --------------------------------------------------------------------------

FPS = 60                       # the clips are exactly 60 fps, constant
OUT_W, OUT_H = 780, 1170       # delivery size (2:3)
WINDOW_PT = (402.0, 603.0)     # the kept window, in pt of a 402 pt-wide screen
DEFAULT_SCREEN_W_PT = 402.0

# Colour tags read with ffprobe from premium_promo_videos/ios/business_hours.mp4
# (all old clips are tagged the same): bt709 primaries/transfer/matrix, limited
# ("tv") range, chroma siting "left".  --colour-ref can re-read them from a clip.
COLOUR_TAGS = {
    "color_primaries": "bt709",
    "color_trc": "bt709",
    "colorspace": "bt709",
    "color_range": "tv",
    "chroma_sample_location": "left",
}

SEAM_THRESHOLD = 0.5 / 255.0   # mean abs grey difference first-vs-last (0..1)


# --------------------------------------------------------------------------
# Ring style, measured on the old clips
# --------------------------------------------------------------------------
#
# Measured on premium_promo_videos/ios/business_hours.mp4 (tap on the chevron,
# centre (651.0, 505.15) px) and cross-checked frame by frame on
# ios/business_location.mp4 (centre (616.85, 615.1) px) and the Android twin;
# all three carry the identical overlay animation.  The old clips are 720 px
# wide for a 390 pt-class screen, i.e. 1.846 px/pt; the numbers below are the
# raw measurements in those pixels and are converted to pt on use.
#
# What the overlay is: a solid iOS-blue disc with a hole (an annulus), alpha
# blended ("normal") at low opacity.  The inner and outer radii animate on
# separate curves (the ring gets thicker as it grows), the opacity fades in
# during the approach, stays at the maximum through the touch, and fades out
# linearly while the ring thins to nothing after the release.  There is never a
# filled disc: at the touch the ring is a small thick annulus with a 42 px
# (23 pt) hole.
#
# Colour / opacity (least-squares separation of alpha and colour on mixed
# backgrounds, 7 frames, two clips): colour (0..7, 122..127, 251..255) at
# alpha 0.151..0.156 -> #007AFF at alpha 0.152.  Over white it reads as
# (216, 235, 255) = #D8EBFF.  Edges are plain antialiased (no feather).
#
# Timing: T is the frame given by the tap's "t" - the frame in which the app
# first reacts.  The ring lands (reaches its contracted size) one frame before
# T, is held at T, and starts expanding/fading at T+1.  It first appears, at
# alpha 0.006, 27 frames (0.45 s) before T; by 25 frames before T it is
# plainly visible.

OLD_PX_PER_PT = 720.0 / 390.0

# (offset from T, inner radius px, outer radius px, alpha) - approach + landing
RING_APPROACH_PX = (
    (-27, 29.8, 31.0, 0.006),
    (-26, 34.5, 37.0, 0.008),
    (-25, 40.7, 43.3, 0.019),
    (-24, 46.5, 51.5, 0.039),
    (-23, 52.7, 59.9, 0.055),
    (-22, 59.0, 68.9, 0.066),
    (-21, 65.0, 78.2, 0.074),
    (-20, 71.1, 87.9, 0.094),
    (-19, 76.5, 97.6, 0.101),
    (-18, 81.8, 106.9, 0.105),
    (-17, 86.4, 116.0, 0.117),
    (-16, 90.5, 124.2, 0.125),
    (-15, 94.0, 131.8, 0.133),
    (-14, 96.8, 137.9, 0.136),
    (-13, 98.9, 142.5, 0.144),
    (-12, 100.2, 145.4, 0.152),
    (-11, 100.7, 146.6, 0.152),   # largest: outer D 293 px = 159 pt
    (-10, 97.9, 144.8, 0.152),
    (-9, 90.1, 139.6, 0.152),
    (-8, 79.6, 131.3, 0.152),
    (-7, 67.2, 120.8, 0.152),
    (-6, 55.0, 108.1, 0.152),
    (-5, 43.9, 94.4, 0.152),
    (-4, 34.4, 81.0, 0.152),
    (-3, 27.2, 69.4, 0.152),
    (-2, 22.9, 61.1, 0.152),
    (-1, 21.2, 58.0, 0.152),      # landed (frame 30 of the old clips)
)
# held state (frames 30-31 of the old clips): inner 21.5 px, outer 58.1 px
RING_HOLD_PX = (21.5, 58.1, 0.152)
# (offset from the first release frame, inner, outer, alpha) - frames 32..47
RING_RELEASE_PX = (
    (0, 22.2, 59.1, 0.144),
    (1, 23.8, 60.2, 0.136),
    (2, 25.7, 61.9, 0.133),
    (3, 27.9, 63.7, 0.125),
    (4, 30.7, 65.6, 0.117),
    (5, 33.9, 67.7, 0.105),
    (6, 37.5, 69.6, 0.101),
    (7, 41.2, 71.4, 0.086),
    (8, 45.6, 73.0, 0.074),
    (9, 50.1, 74.6, 0.066),
    (10, 54.5, 75.9, 0.055),
    (11, 59.1, 76.8, 0.043),
    (12, 63.9, 77.1, 0.035),
    (13, 68.0, 78.0, 0.019),
    (14, 72.5, 77.5, 0.016),
    (15, 75.5, 77.5, 0.004),
)


@dataclass(frozen=True)
class RingStyle:
    """The tap indicator of the old clips, in pt of the (402 pt) screen.

    colour      overlay colour, blended with "normal" alpha blending
    approach    (offset from T, inner r pt, outer r pt, alpha) ... offsets -27..-1
    hold        (inner r pt, outer r pt, alpha) while the finger is down
    release     (offset from release start, inner, outer, alpha) ... 0..15
    """
    colour: Tuple[int, int, int] = (0, 122, 255)
    approach: Tuple[Tuple[int, float, float, float], ...] = tuple(
        (k, ri / OLD_PX_PER_PT, ro / OLD_PX_PER_PT, a) for k, ri, ro, a in RING_APPROACH_PX)
    hold: Tuple[float, float, float] = (RING_HOLD_PX[0] / OLD_PX_PER_PT,
                                        RING_HOLD_PX[1] / OLD_PX_PER_PT, RING_HOLD_PX[2])
    release: Tuple[Tuple[int, float, float, float], ...] = tuple(
        (k, ri / OLD_PX_PER_PT, ro / OLD_PX_PER_PT, a) for k, ri, ro, a in RING_RELEASE_PX)

    @property
    def first_offset(self) -> int:
        return self.approach[0][0]

    @property
    def release_frames(self) -> int:
        return self.release[-1][0] + 1


RING = RingStyle()


# --------------------------------------------------------------------------
# Taps
# --------------------------------------------------------------------------

@dataclass
class Tap:
    index: int
    kind: str                 # tap | press | drag
    frame: int                # T: output frame of the touch-down (app reacts)
    x_pt: float               # full-screen pt
    y_pt: float
    hold_s: float = 0.0       # press
    to_pt: Optional[Tuple[float, float]] = None   # drag
    duration_s: float = 0.0   # drag
    easing: str = "easeInOut" # drag easing matching OfflineDemoFinger.Easing
    progress: Optional[List[float]] = None  # Client samples, including rests at both ends.
    path_pt: Optional[List[Tuple[float, float]]] = None  # Multi-leg drag, one sample per frame.

    def describe(self) -> str:
        s = f"#{self.index} {self.kind} T=frame {self.frame} ({self.frame / FPS:.3f} s) at ({self.x_pt:g}, {self.y_pt:g}) pt"
        if self.kind == "press":
            s += f" hold {self.hold_s:g} s"
        if self.kind == "drag":
            s += f" -> ({self.to_pt[0]:g}, {self.to_pt[1]:g}) pt over {self.duration_s:g} s"
        return s


def load_taps(path: str, screen_w_pt: float) -> List[Tap]:
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    if "screen_width_pt" in doc and abs(float(doc["screen_width_pt"]) - screen_w_pt) > 1e-6:
        raise SystemExit(f"taps.json screen_width_pt={doc['screen_width_pt']} does not match "
                         f"--screen-width-pt {screen_w_pt:g}; tap coordinates would be ambiguous")
    taps = []
    held = None
    for i, item in enumerate(doc.get("taps", [])):
        kind = str(item.get("kind", "tap")).lower()
        if kind not in ("tap", "press", "drag"):
            raise SystemExit(f"tap #{i}: unknown kind {kind!r}")
        if "frame" in item:
            frame = int(round(float(item["frame"])))
        elif "t" in item:
            frame = int(round(float(item["t"]) * FPS))
        else:
            raise SystemExit(f"tap #{i}: needs 't' (seconds) or 'frame'")
        tap = Tap(index=i, kind=kind, frame=frame, x_pt=float(item["x"]), y_pt=float(item["y"]))
        if kind == "press":
            tap.hold_s = float(item.get("hold", 0.5))
        if kind == "drag":
            if "to" not in item:
                raise SystemExit(f"tap #{i}: drag needs 'to': [x, y]")
            tap.to_pt = (float(item["to"][0]), float(item["to"][1]))
            tap.duration_s = float(item.get("duration", 0.4))
            tap.easing = str(item.get("easing", "easeInOut"))
            if "path" in item:
                # The client sampled a two-dimensional movement, including
                # lift and overshoot. Preserve both axes on the output clock.
                path_pt = item["path"]
                if (not isinstance(path_pt, list) or "progress" in item
                        or not math.isfinite(tap.duration_s) or tap.duration_s < 1 / FPS
                        or len(path_pt) != round(tap.duration_s * FPS) + 1
                        or any(not isinstance(p, list) or len(p) != 2 or any(
                            type(v) not in (int, float) or not math.isfinite(v) for v in p) for p in path_pt)
                        or path_pt[0] != [tap.x_pt, tap.y_pt] or tuple(path_pt[-1]) != tap.to_pt):
                    raise ValueError(f"Invalid sampled path for tap #{i}")
                tap.path_pt = [(x, y) for x, y in path_pt]
            if "progress" in item:
                values = item["progress"]
                if (not isinstance(values, list) or len(values) < 2 or values[0] != 0 or values[-1] != 1
                        or any(type(v) not in (int, float) or not math.isfinite(v) for v in values)):
                    raise ValueError(f"Invalid drag progress for tap #{i}")
                tap.progress = values
        if held is not None or item.get("resumeDrag") or item.get("keepDown"):
            if (held is not None) != bool(item.get("resumeDrag")) or tap.progress is None or tap.to_pt is None:
                raise ValueError(f"Missing sampled drag or continuation at tap #{i}")
            tx, ty = tap.to_pt
            points = [(tap.x_pt + (tx - tap.x_pt) * u, tap.y_pt + (ty - tap.y_pt) * u)
                      for u in tap.progress]
            if held is None:
                tap.path_pt = points
            else:
                # The runner keeps the finger down while waiting for the
                # next cue. Include the actual time spent at the turnaround.
                offset = tap.frame - held.frame
                gap = offset - len(held.path_pt)
                if held.to_pt != (tap.x_pt, tap.y_pt) or not -1 <= gap <= 60 * FPS:
                    raise ValueError(f"Discontinuous drag at tap #{i}")
                held.path_pt = held.path_pt[:offset] + [held.to_pt] * gap + points
                held.to_pt = tap.to_pt
                held.duration_s = (len(held.path_pt) - 1) / FPS
                tap = held
            tap.progress = None
            if item.get("keepDown"):
                held = tap
                continue
            held = None
        taps.append(tap)
    if held is not None:
        raise ValueError("Unreleased drag at end of tap log")
    return taps


def smoothstep(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def apply_drag_easing(u: float, easing: str) -> float:
    u = min(1.0, max(0.0, u))
    if easing == "linear":
        return u
    if easing == "easeIn":
        return u * u * u
    if easing == "easeOut":
        return 1.0 - (1.0 - u) ** 3
    if easing == "fling":
        v = (0.35 * u + (0.65 / 0.3) * u * u) if u < 0.15 else (u - 0.04875)
        return 1.0 - (1.0 - v / 0.95125) ** 3.5
    # Default: cubic easeInOut (exact match to OfflineDemoFinger.Easing.easeInOut)
    return (4.0 * u * u * u) if u < 0.5 else (1.0 - ((-2.0 * u + 2.0) ** 3) * 0.5)


def tap_schedule(tap: Tap, style: RingStyle, px_per_pt: float, window_y0_pt: float,
                 crop_w: int, crop_h: int) -> Dict[int, Tuple[float, float, float, float, float]]:
    """Map output frame -> (cx px, cy px, inner px, outer px, alpha) for one tap.

    Pixel coordinates are in the cropped window.  Returns an empty dict (and
    the caller reports it) when the touch point is outside the window.
    """
    def to_px(x_pt: float, y_pt: float) -> Tuple[float, float]:
        return x_pt * px_per_pt, (y_pt - window_y0_pt) * px_per_pt

    cx, cy = to_px(tap.x_pt, tap.y_pt)
    inside = 0 <= cx < crop_w and 0 <= cy < crop_h
    if tap.kind == "drag" and tap.to_pt is not None:
        tx, ty = to_px(*tap.to_pt)
        inside = inside or (0 <= tx < crop_w and 0 <= ty < crop_h)
    if not inside:
        return {}

    sched: Dict[int, Tuple[float, float, float, float, float]] = {}
    T = tap.frame
    for k, ri, ro, a in style.approach:
        sched[T + k] = (cx, cy, ri * px_per_pt, ro * px_per_pt, a)

    hri, hro, ha = style.hold
    if tap.kind == "tap":
        hold_frames = [T]                         # landed at T-1, held at T
        release_start = T + 1
        end_pos = (cx, cy)
    elif tap.kind == "press":
        n = max(1, int(round(tap.hold_s * FPS)))
        hold_frames = list(range(T, T + n))       # held T .. T+n-1
        release_start = T + n
        end_pos = (cx, cy)
    elif tap.path_pt is not None:
        for j, point in enumerate(tap.path_pt):
            sched[T + j] = (*to_px(*point), hri * px_per_pt, hro * px_per_pt, ha)
        hold_frames = []
        release_start = T + len(tap.path_pt)
        end_pos = to_px(*tap.path_pt[-1])
    else:  # drag: moves from T to T+n (ease in-out), releases after arriving
        n = len(tap.progress) - 1 if tap.progress is not None else max(1, int(round(tap.duration_s * FPS)))
        tx, ty = to_px(*tap.to_pt)
        hold_frames = []
        for j in range(0, n + 1):
            u = tap.progress[j] if tap.progress is not None else apply_drag_easing(j / n, tap.easing)
            sched[T + j] = (cx + (tx - cx) * u, cy + (ty - cy) * u, hri * px_per_pt, hro * px_per_pt, ha)
        release_start = T + n + 1
        end_pos = (tx, ty)
    for f in hold_frames:
        sched[f] = (cx, cy, hri * px_per_pt, hro * px_per_pt, ha)
    for k, ri, ro, a in style.release:
        sched[release_start + k] = (end_pos[0], end_pos[1], ri * px_per_pt, ro * px_per_pt, a)
    return sched


def composite_ring(frame: np.ndarray, cx: float, cy: float, r_in: float, r_out: float,
                   alpha: float, colour: Sequence[int]) -> None:
    """Alpha-blend a sculpted V3 tactile glass tap ring into an RGB uint8 frame, in place.

    Combines an analytically antialiased translucent Telegram-blue annulus with a delicate
    luminous inner rim, crisp outer accent stroke, subtle feathered halo, and soft inner press
    bloom while keeping coverage tightly bounded within r_out + 4 px (preserving verify --taps).
    """
    if alpha <= 0.0 or r_out <= 0.0:
        return
    H, W = frame.shape[:2]
    pad = 4.0
    x0 = max(0, int(math.floor(cx - r_out - pad)))
    x1 = min(W, int(math.ceil(cx + r_out + pad)))
    y0 = max(0, int(math.floor(cy - r_out - pad)))
    y1 = min(H, int(math.ceil(cy + r_out + pad)))
    if x1 <= x0 or y1 <= y0:
        return
    xs = (np.arange(x0, x1, dtype=np.float32) + 0.5) - np.float32(cx)
    ys = (np.arange(y0, y1, dtype=np.float32) + 0.5) - np.float32(cy)
    r = np.sqrt(xs[None, :] ** 2 + ys[:, None] ** 2)

    # Core translucent annulus with silky subpixel edge coverage
    outer_cov = np.clip((r_out + 0.75 - r) / 1.5, 0.0, 1.0)
    if r_in > 0.0:
        inner_cov = np.clip((r - r_in + 0.75) / 1.5, 0.0, 1.0)
        annulus = outer_cov * inner_cov
    else:
        annulus = outer_cov

    # Delicate 2.2 px outer feathered aura + crisp outer rim + luminous inner highlight
    ring_w = max(2.0, r_out - r_in)
    outer_rim = np.exp(-((r - (r_out - 0.8)) / 1.45) ** 2) * np.clip((r_out + 3.0 - r) / 2.5, 0.0, 1.0)
    inner_rim = np.exp(-((r - (r_in + 1.0)) / 1.35) ** 2) * annulus if r_in > 1.5 else np.zeros_like(r)

    # Subtle tactile inner press disc when contracted near touch-down
    press_factor = max(0.0, min(1.0, (95.0 - r_out) / 40.0))
    inner_disc = (np.clip((r_in + 0.5 - r) / 1.5, 0.0, 1.0) * (0.20 * press_factor)) if r_in > 0.0 else 0.0

    # Subtle radial density falloff across the ring band for glass-like depth
    norm_band = np.clip((r - r_in) / ring_w, 0.0, 1.0) if r_in > 0.0 else np.clip(r / max(1.0, r_out), 0.0, 1.0)
    band_weight = 0.88 + 0.24 * np.sin(norm_band * math.pi)

    base_a = np.clip((annulus * band_weight + inner_disc) * np.float32(alpha * 1.08), 0.0, 0.45)
    rim_a = np.clip(outer_rim * np.float32(alpha * 0.82), 0.0, 0.34)
    hi_a = np.clip(inner_rim * np.float32(alpha * 0.52), 0.0, 0.25)

    region = frame[y0:y1, x0:x1].astype(np.float32)
    col_core = np.asarray(colour, dtype=np.float32)
    col_rim = np.array([min(255.0, col_core[0] + 24.0), min(255.0, col_core[1] + 38.0), 255.0], dtype=np.float32)
    col_hi = np.array([215.0, 238.0, 255.0], dtype=np.float32)

    out = region * (1.0 - base_a[..., None]) + col_core * base_a[..., None]
    out = out * (1.0 - rim_a[..., None]) + col_rim * rim_a[..., None]
    out = out * (1.0 - hi_a[..., None]) + col_hi * hi_a[..., None]
    frame[y0:y1, x0:x1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)


class AvatarPopOverlay:
    """Floating circular 60fps video avatar zoom-pop (31_animated_userpics flagship polish).

    Renders synchronized frames from a 60fps square avatar video inside a crisp circular mask
    with a delicate luminous white/rose rim and soft elevation drop shadow, expanding smoothly
    on a damped spring curve over the chat-list or chat-header avatar.
    """

    def __init__(self, spec_path: str, px_per_pt: float, window_y0_pt: float, log=print):
        with open(spec_path, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
        base_dir = os.path.dirname(os.path.abspath(spec_path))
        vid_path = doc["video"]
        if not os.path.isabs(vid_path):
            vid_path = os.path.join(base_dir, vid_path)
        self.src = VideoSource(vid_path)
        self.vid_frames: List[np.ndarray] = list(self.src.frames((0, 0, self.src.width, self.src.height), 0, self.src.count))
        self.pops = doc.get("pops", [])
        self.px_per_pt = px_per_pt
        self.window_y0_pt = window_y0_pt
        self._mask_cache: Dict[int, Tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        log(f"  avatar-pop: {vid_path} ({len(self.vid_frames)} frames), {len(self.pops)} pop window(s)")

    def _circle_assets(self, diam: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        if diam not in self._mask_cache:
            # Soft elevation shadow (padded by shadow_pad on each side)
            pad = max(16, int(round(diam * 0.24)))
            sw = diam + 2 * pad
            yy, xx = np.mgrid[0:sw, 0:sw].astype(np.float32)
            c = (sw - 1) * 0.5
            r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2)
            rad = diam * 0.5
            # Circle fill alpha (1.5 px analytic AA)
            fill = np.clip((rad + 0.75 - r) / 1.5, 0.0, 1.0)
            # Crisp 2.5 px luminous white/blush rim
            rim_w = max(2.2, diam * 0.022)
            rim = np.exp(-((r - (rad - rim_w * 0.45)) / (rim_w * 0.55)) ** 2) * np.clip((rad + 1.0 - r) / 1.5, 0.0, 1.0)
            # Multi-layer feathered ambient drop shadow (offset downward slightly by 6% of diam)
            sy_off = max(3.0, diam * 0.055)
            rs = np.sqrt((xx - c) ** 2 + (yy - (c + sy_off)) ** 2)
            blur = max(8.0, diam * 0.12)
            shadow = np.exp(-np.maximum(0.0, rs - rad * 0.96) ** 2 / (2.0 * blur * blur)) * 0.40
            shadow *= (1.0 - fill)
            self._mask_cache[diam] = (fill, rim, shadow)
        return self._mask_cache[diam]

    @staticmethod
    def _spring_in(u: float) -> float:
        """Crisp Apple-like damped spring from 0 to 1 with ~6% overshoot."""
        if u <= 0.0:
            return 0.0
        if u >= 1.0:
            return 1.0
        return 1.0 - math.exp(-6.2 * u) * math.cos(1.65 * math.pi * u)

    def apply(self, frame_index: int, frame: np.ndarray) -> None:
        H, W = frame.shape[:2]
        for pop in self.pops:
            s0 = int(pop["start"])
            p0 = int(pop["peak_start"])
            p1 = int(pop["peak_end"])
            s1 = int(pop["end"])
            if frame_index < s0 or frame_index > s1:
                continue
            if frame_index <= p0:
                u = (frame_index - s0) / max(1.0, float(p0 - s0))
                t = self._spring_in(u)
                fade = min(1.0, u * 4.0)
            elif frame_index <= p1:
                t = 1.0 + 0.014 * math.sin(2.0 * math.pi * (frame_index - p0) / max(24.0, float(p1 - p0)))
                fade = 1.0
            else:
                u = (frame_index - p1) / max(1.0, float(s1 - p1))
                e = ease_cubic_bezier(0.32, 0.0, 0.18, 1.0, u)
                t = 1.0 - e
                fade = max(0.0, 1.0 - max(0.0, (u - 0.72) / 0.28))

            r_small = float(pop["r_small_pt"]) * self.px_per_pt
            r_big = float(pop["r_big_pt"]) * self.px_per_pt
            rad = max(4.0, r_small + (r_big - r_small) * t)
            diam = max(8, int(round(rad * 2.0)))

            # Optional gentle center shift so popped circle stays beautifully clear of screen edges
            cx0 = float(pop["x_pt"]) * self.px_per_pt
            cy0 = (float(pop["y_pt"]) - self.window_y0_pt) * self.px_per_pt
            cx1 = float(pop.get("peak_x_pt", pop["x_pt"])) * self.px_per_pt
            cy1 = (float(pop.get("peak_y_pt", pop["y_pt"])) - self.window_y0_pt) * self.px_per_pt
            tc = min(1.0, max(0.0, t))
            cx = cx0 + (cx1 - cx0) * tc
            cy = cy0 + (cy1 - cy0) * tc

            vid_idx = (frame_index + int(pop.get("video_offset_frames", 0))) % len(self.vid_frames)
            vimg = Image.fromarray(self.vid_frames[vid_idx]).resize((diam, diam), Image.LANCZOS)
            vnp = np.asarray(vimg, dtype=np.float32)

            fill, rim, shadow = self._circle_assets(diam)
            sw = fill.shape[0]
            pad = (sw - diam) // 2
            px = int(round(cx)) - sw // 2
            py = int(round(cy)) - sw // 2

            x0, y0 = max(0, px), max(0, py)
            x1, y1 = min(W, px + sw), min(H, py + sw)
            if x1 <= x0 or y1 <= y0:
                continue

            sx0, sy0 = x0 - px, y0 - py
            sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

            bg = frame[y0:y1, x0:x1].astype(np.float32)
            sh = shadow[sy0:sy1, sx0:sx1, None] * (fade * tc)
            out = bg * (1.0 - sh)

            # Composite circular video frame inside padded region
            vx0, vy0 = max(x0, px + pad), max(y0, py + pad)
            vx1, vy1 = min(x1, px + pad + diam), min(y1, py + pad + diam)
            if vx1 > vx0 and vy1 > vy0:
                fsub = fill[vy0 - py:vy1 - py, vx0 - px:vx1 - px, None] * fade
                vsub = vnp[vy0 - (py + pad):vy1 - (py + pad), vx0 - (px + pad):vx1 - (px + pad)]
                oy0, oy1 = vy0 - y0, vy1 - y0
                ox0, ox1 = vx0 - x0, vx1 - x0
                out[oy0:oy1, ox0:ox1] = out[oy0:oy1, ox0:ox1] * (1.0 - fsub) + vsub * fsub

            # Luminous glass rim border
            rm = rim[sy0:sy1, sx0:sx1, None] * (fade * (0.45 + 0.45 * tc))
            rim_col = np.array([255.0, 244.0, 250.0], dtype=np.float32)
            out = out * (1.0 - rm) + rim_col * rm
            frame[y0:y1, x0:x1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)


class Overlay:
    """All taps of a clip, resolved to per-frame ring states."""

    def __init__(self, taps: List[Tap], style: RingStyle, px_per_pt: float, window_y0_pt: float,
                 crop_w: int, crop_h: int, log=print):
        self.style = style
        self.states: Dict[int, List[Tuple[float, float, float, float, float]]] = {}
        self.taps = taps
        for tap in taps:
            sched = tap_schedule(tap, style, px_per_pt, window_y0_pt, crop_w, crop_h)
            if not sched:
                log(f"  dropped {tap.describe()}: outside the kept window")
                continue
            frames = sorted(sched)
            log(f"  {tap.describe()}  -> ring frames {frames[0]}..{frames[-1]}")
            for f, st in sched.items():
                self.states.setdefault(f, []).append(st)

    def apply(self, frame_index: int, frame: np.ndarray) -> None:
        for cx, cy, ri, ro, a in self.states.get(frame_index, ()):
            composite_ring(frame, cx, cy, ri, ro, a, self.style.colour)

    @property
    def first_frame(self) -> Optional[int]:
        return min(self.states) if self.states else None

    @property
    def last_frame(self) -> Optional[int]:
        return max(self.states) if self.states else None


# --------------------------------------------------------------------------
# ffmpeg helpers
# --------------------------------------------------------------------------

def find_tool(name: str) -> str:
    for cand in (shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"):
        if cand and os.path.exists(cand):
            return cand
    raise SystemExit(f"{name} not found on PATH")


FFMPEG = None
FFPROBE = None
_FPS_MODE_FLAG = None


def ffmpeg() -> str:
    global FFMPEG
    if FFMPEG is None:
        FFMPEG = find_tool("ffmpeg")
    return FFMPEG


def ffprobe() -> str:
    global FFPROBE
    if FFPROBE is None:
        FFPROBE = find_tool("ffprobe")
    return FFPROBE


def passthrough_flags() -> List[str]:
    """['-fps_mode', 'passthrough'] on ffmpeg >= 5.1, ['-vsync', 'passthrough'] before."""
    global _FPS_MODE_FLAG
    if _FPS_MODE_FLAG is None:
        try:
            out = subprocess.run([ffmpeg(), "-hide_banner", "-h", "long"], capture_output=True,
                                 text=True, timeout=30).stdout
        except Exception:
            out = ""
        _FPS_MODE_FLAG = "-fps_mode" if "-fps_mode" in out else "-vsync"
    return [_FPS_MODE_FLAG, "passthrough"]


def run(cmd: List[str], **kw) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if res.returncode != 0:
        raise SystemExit("command failed: " + " ".join(cmd) + "\n" + res.stderr.strip())
    return res


def probe(path: str, count_frames: bool = False) -> dict:
    cmd = [ffprobe(), "-v", "error"]
    if count_frames:
        cmd.append("-count_frames")
    cmd += ["-show_entries",
            "stream=index,codec_type,codec_name,profile,level,width,height,pix_fmt,r_frame_rate,"
            "avg_frame_rate,nb_frames,nb_read_frames,duration,time_base,color_space,color_transfer,"
            "color_primaries,color_range,chroma_location:format=duration,nb_streams,format_name",
            "-of", "json", path]
    res = run(cmd)
    return json.loads(res.stdout)


def video_stream(info: dict) -> dict:
    for s in info.get("streams", []):
        if s.get("codec_type") == "video":
            return s
    raise SystemExit("no video stream found")


def parse_rate(s: str) -> float:
    if not s or s == "0/0":
        return 0.0
    if "/" in s:
        a, b = s.split("/")
        return float(a) / float(b) if float(b) else 0.0
    return float(s)


def read_exact(stream, n: int) -> bytes:
    buf = bytearray(n)
    view = memoryview(buf)
    got = 0
    while got < n:
        k = stream.readinto(view[got:])
        if not k:
            break
        got += k
    return bytes(buf[:got])


# --------------------------------------------------------------------------
# Frame sources
# --------------------------------------------------------------------------

class FrameSource:
    width: int
    height: int
    count: int
    kind: str

    def frames(self, crop: Tuple[int, int, int, int], start: int, count: int) -> Iterator[np.ndarray]:
        raise NotImplementedError

    def frame(self, crop: Tuple[int, int, int, int], index: int) -> np.ndarray:
        raise NotImplementedError


class VideoSource(FrameSource):
    """A video file, decoded by ffmpeg with timestamps passed through (no resampling)."""

    kind = "video"

    def __init__(self, path: str):
        self.path = path
        info = probe(path, count_frames=True)
        vs = video_stream(info)
        self.width = int(vs["width"])
        self.height = int(vs["height"])
        self.count = int(vs.get("nb_read_frames") or vs.get("nb_frames") or 0)
        self.r_frame_rate = vs.get("r_frame_rate", "")
        self.avg_frame_rate = vs.get("avg_frame_rate", "")
        self.pix_fmt = vs.get("pix_fmt", "")
        cs = vs.get("color_space") or "unknown"
        cr = vs.get("color_range") or "unknown"
        self.in_matrix = cs if cs in ("bt709", "bt601", "smpte170m", "bt470bg", "bt2020nc", "bt2020ncl", "fcc", "smpte240m") else "bt709"
        if self.in_matrix in ("bt601", "smpte170m", "bt470bg"):
            self.in_matrix = "bt601"
        self.in_range = "pc" if cr in ("pc", "jpeg", "full") else "tv"
        self.tags_note = f"input tagged matrix={cs} range={cr} -> decoding as {self.in_matrix}/{self.in_range}"

    def _vf(self, crop: Tuple[int, int, int, int]) -> str:
        x, y, w, h = crop
        return (f"scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:"
                f"in_color_matrix={self.in_matrix}:in_range={self.in_range},format=rgb24,"
                f"crop={w}:{h}:{x}:{y}")

    def frames(self, crop, start, count):
        x, y, w, h = crop
        cmd = [ffmpeg(), "-v", "error", "-nostdin", "-i", self.path, "-map", "0:v:0", "-an", "-sn", "-dn",
               *passthrough_flags(), "-vf", self._vf(crop), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        nbytes = w * h * 3
        with tempfile.TemporaryFile() as err:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err)
            idx = 0
            produced = 0
            try:
                while produced < count:
                    data = read_exact(proc.stdout, nbytes)
                    if len(data) < nbytes:
                        break
                    if idx >= start:
                        yield np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3).copy()
                        produced += 1
                    idx += 1
            finally:
                try:
                    proc.stdout.close()
                except Exception:
                    pass
                if proc.poll() is None:
                    proc.terminate()
                proc.wait()
            if produced < count:
                err.seek(0)
                raise SystemExit(f"decoding {self.path} stopped after {idx} frames (wanted {start + count}): "
                                 + err.read().decode(errors="replace").strip())

    def frame(self, crop, index):
        x, y, w, h = crop
        cmd = [ffmpeg(), "-v", "error", "-nostdin", "-i", self.path, "-map", "0:v:0", "-an", "-sn", "-dn",
               *passthrough_flags(), "-vf", f"select=eq(n\\,{index})," + self._vf(crop), "-frames:v", "1",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        res = subprocess.run(cmd, capture_output=True)
        nbytes = w * h * 3
        if res.returncode != 0 or len(res.stdout) < nbytes:
            raise SystemExit(f"could not decode frame {index} of {self.path}: {res.stderr.decode(errors='replace').strip()}")
        return np.frombuffer(res.stdout[:nbytes], dtype=np.uint8).reshape(h, w, 3).copy()


def natural_key(name: str):
    nums = re.findall(r"\d+", name)
    return (int(nums[-1]) if nums else -1, name)


class DirSource(FrameSource):
    """A directory of numbered PNG/JPG frames (one file per frame, 60 fps)."""

    kind = "frames"

    def __init__(self, path: str):
        self.path = path
        names = [n for n in os.listdir(path) if n.lower().endswith((".png", ".jpg", ".jpeg"))]
        if not names:
            raise SystemExit(f"no PNG/JPG frames in {path}")
        self.files = [os.path.join(path, n) for n in sorted(names, key=natural_key)]
        self.count = len(self.files)
        with Image.open(self.files[0]) as im:
            self.width, self.height = im.size
        self.r_frame_rate = f"{FPS}/1"
        self.avg_frame_rate = f"{FPS}/1"
        self.pix_fmt = "rgb"
        self.tags_note = f"{self.count} frame files"

    def _load(self, i: int, crop) -> np.ndarray:
        x, y, w, h = crop
        with Image.open(self.files[i]) as im:
            im = im.convert("RGB")
            if im.size != (self.width, self.height):
                raise SystemExit(f"{self.files[i]}: size {im.size} differs from the first frame {(self.width, self.height)}")
            return np.asarray(im.crop((x, y, x + w, y + h)), dtype=np.uint8).copy()

    def frames(self, crop, start, count):
        for i in range(start, min(self.count, start + count)):
            yield self._load(i, crop)

    def frame(self, crop, index):
        return self._load(index, crop)


def open_source(path: str) -> FrameSource:
    if os.path.isdir(path):
        return DirSource(path)
    if not os.path.exists(path):
        raise SystemExit(f"input not found: {path}")
    return VideoSource(path)


# --------------------------------------------------------------------------
# Geometry
# --------------------------------------------------------------------------

@dataclass
class Geometry:
    px_per_pt: float
    window_y0_pt: float
    crop: Tuple[int, int, int, int]   # x, y, w, h in input px

    def describe(self) -> str:
        x, y, w, h = self.crop
        return (f"{self.px_per_pt:.4f} px/pt, window y0 = {self.window_y0_pt:g} pt "
                f"-> crop {w}x{h} at (+{x}, +{y}) px")


def resolve_geometry(src: FrameSource, region: str, screen_w_pt: float) -> Geometry:
    px_per_pt = src.width / screen_w_pt
    win_w_pt, win_h_pt = WINDOW_PT[0] * screen_w_pt / DEFAULT_SCREEN_W_PT, WINDOW_PT[1] * screen_w_pt / DEFAULT_SCREEN_W_PT
    screen_h_pt = src.height / px_per_pt
    if region == "top":
        y0_pt = 0.0
    elif region == "bottom":
        y0_pt = screen_h_pt - win_h_pt
    else:
        try:
            y0_pt = float(region)
        except ValueError:
            raise SystemExit(f"--region must be top, bottom or a number of pt, not {region!r}")
    y0 = int(round(y0_pt * px_per_pt))
    h = int(round(win_h_pt * px_per_pt))
    w = int(round(win_w_pt * px_per_pt))
    if w != src.width:
        raise SystemExit(f"input width {src.width} px is not {win_w_pt:g} pt x {px_per_pt:.4f} px/pt")
    if y0 < 0 or y0 + h > src.height:
        raise SystemExit(f"window y0={y0_pt:g} pt (+{h / px_per_pt:g} pt) does not fit the "
                         f"{screen_h_pt:g} pt tall input")
    if abs(w / h - OUT_W / OUT_H) > 1e-3:
        raise SystemExit(f"crop {w}x{h} is not 2:3")
    return Geometry(px_per_pt=px_per_pt, window_y0_pt=y0_pt, crop=(0, y0, w, h))


# --------------------------------------------------------------------------
# Finishing pipeline
# --------------------------------------------------------------------------

def downscale(frame: np.ndarray) -> np.ndarray:
    im = Image.fromarray(frame)
    if im.size != (OUT_W, OUT_H):
        im = im.resize((OUT_W, OUT_H), Image.LANCZOS)
    return np.asarray(im, dtype=np.uint8)


def grey(frame: np.ndarray) -> np.ndarray:
    f = frame.astype(np.float32)
    return 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]


def encoder_cmd(out_path: str, crf: float, preset: str, tags: dict) -> List[str]:
    x264 = (f"rc-lookahead=0:colorprim={tags['color_primaries']}:transfer={tags['color_trc']}:"
            f"colormatrix={tags['colorspace']}")
    return [ffmpeg(), "-v", "error", "-nostdin", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
            "-an",
            "-vf", (f"scale=out_color_matrix={tags['colorspace']}:out_range={tags['color_range']}:"
                    f"flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p"),
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-profile:v", "high", "-level", "5.1",
            "-pix_fmt", "yuv420p", "-bf", "0", "-x264-params", x264, "-g", str(FPS),
            "-color_primaries", tags["color_primaries"], "-color_trc", tags["color_trc"],
            "-colorspace", tags["colorspace"], "-color_range", tags["color_range"],
            "-chroma_sample_location", tags["chroma_sample_location"],
            "-video_track_timescale", str(FPS * 1000), *passthrough_flags(),
            "-movflags", "+faststart", out_path]


def concat_seam(body: str, out_path: str) -> None:
    """Append a copy of the body's first access unit (the IDR of frame 0) as the last frame.

    Two entries of the same file through the concat demuxer with -c copy: the
    second entry is cut after its first packet (outpoint).  The copied IDR
    decodes to exactly the same picture as frame 0 and shares the body's SPS/PPS
    (one profile/level in the track), so any decoder shows a bit-identical seam.
    """
    with tempfile.NamedTemporaryFile("w", suffix=".txt", dir=os.path.dirname(os.path.abspath(out_path)),
                                     delete=False) as fh:
        esc = os.path.abspath(body).replace("'", r"'\''")
        fh.write(f"file '{esc}'\nfile '{esc}'\noutpoint {0.5 / FPS:.6f}\n")
        lst = fh.name
    try:
        run([ffmpeg(), "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", lst,
             "-map", "0:v:0", "-c", "copy", "-video_track_timescale", str(FPS * 1000),
             "-movflags", "+faststart", out_path])
    finally:
        os.unlink(lst)


def decode_yuv_frames(path: str, indices: Sequence[int]) -> List[np.ndarray]:
    """Decode the given frames of an mp4 natively (yuv420p bytes, no conversion)."""
    info = probe(path)
    vs = video_stream(info)
    w, h = int(vs["width"]), int(vs["height"])
    sel = "+".join(f"eq(n\\,{i})" for i in indices)
    cmd = [ffmpeg(), "-v", "error", "-nostdin", "-i", path, "-map", "0:v:0", "-an", *passthrough_flags(),
           "-vf", f"select={sel}", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        raise SystemExit(res.stderr.decode(errors="replace"))
    n = w * h * 3 // 2
    data = res.stdout
    out = [np.frombuffer(data[i * n:(i + 1) * n], dtype=np.uint8) for i in range(len(data) // n)]
    if len(out) != len(indices):
        raise SystemExit(f"expected {len(indices)} frames from {path}, decoded {len(out)}")
    return out


def luma_plane(yuv: np.ndarray, w: int, h: int) -> np.ndarray:
    return yuv[: w * h].reshape(h, w)



# --------------------------------------------------------------------------
# Dynamic Island removal (iOS captures) — OFF by default since 2026-11-13 (--island none): the user wants the pill kept;
# the fill below smeared modal / photo / dark backgrounds and its rect swallowed the leftmost signal bar.
# --------------------------------------------------------------------------
# The iPhone 18 Pro simulator renders the Dynamic Island as a black pill in the framebuffer (measured on a
# 1206x2622 take: x 461..891 px, y 42..151 px = 143.7 x 36.7 pt). The old clips had a plain status bar and the
# paywall's phone mock draws its own island over that spot, so the pill is filled with the surrounding background
# (per-row linear interpolation between the pixels just outside the pill) before the overlay and the downscale.

def detect_island(frame: np.ndarray, px_per_pt: float):
    """Bounding rect (x0, y0, x1, y1) in px of a black pill in the status-bar band of a cropped frame, or None."""
    h, w = frame.shape[:2]
    band = frame[: int(60 * px_per_pt)]
    black = band.max(axis=2) < 12
    cx0, cx1 = int(w * 0.30), int(w * 0.70)
    rows = np.where(black[:, cx0:cx1].any(axis=1))[0]
    if len(rows) == 0:
        return None
    y0, y1 = int(rows.min()), int(rows.max())
    cols = np.where(black[y0:y1 + 1, cx0:cx1].any(axis=0))[0] + cx0
    x0, x1 = int(cols.min()), int(cols.max())
    wpt, hpt = (x1 - x0 + 1) / px_per_pt, (y1 - y0 + 1) / px_per_pt
    if not (100 <= wpt <= 170 and 28 <= hpt <= 44):
        return None
    return (x0, y0, x1, y1)


def fill_island(frame: np.ndarray, rect) -> None:
    x0, y0, x1, y1 = rect
    m = 3  # keep clear of the pill's antialiased edge
    xa, xb = max(x0 - m, 0), min(x1 + m, frame.shape[1] - 1)
    ya, yb = max(y0 - m, 0), min(y1 + m, frame.shape[0] - 1)
    n = xb - xa + 1
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)[None, :, None]
    left = frame[ya:yb + 1, xa - 1 if xa > 0 else xa][:, None, :].astype(np.float32)
    right = frame[ya:yb + 1, xb + 1 if xb + 1 < frame.shape[1] else xb][:, None, :].astype(np.float32)
    frame[ya:yb + 1, xa:xb + 1] = np.clip(left + (right - left) * t + 0.5, 0, 255).astype(np.uint8)

def cmd_finish(args) -> int:
    src = open_source(args.inp)
    print(f"input: {args.inp} ({src.kind}) {src.width}x{src.height}, {src.count} frames, "
          f"r_frame_rate {src.r_frame_rate}; {src.tags_note}")
    if src.kind == "video" and abs(parse_rate(src.r_frame_rate) - FPS) > 1e-6:
        if not args.allow_fps:
            raise SystemExit(f"input r_frame_rate is {src.r_frame_rate}, not {FPS}/1 - normalise it first "
                             f"(or pass --allow-fps to take the frames as they come)")
        print("  warning: frame rate is not 60/1; frames are taken 1:1 anyway (--allow-fps)")
    geo = resolve_geometry(src, args.region, args.screen_width_pt)
    print(f"geometry: {geo.describe()}")

    start = args.start_frame
    total = src.count - start if args.frames is None else args.frames
    if start < 0 or total < 2 or start + total > src.count:
        raise SystemExit(f"trim --start-frame {start} --frames {total} does not fit {src.count} input frames")
    print(f"output: {total} frames = {total / FPS:.3f} s, input frames {start}..{start + total - 1}")

    tags = dict(COLOUR_TAGS)
    if args.colour_ref:
        ref = video_stream(probe(args.colour_ref))
        tags.update({"color_primaries": ref.get("color_primaries", tags["color_primaries"]),
                     "color_trc": ref.get("color_transfer", tags["color_trc"]),
                     "colorspace": ref.get("color_space", tags["colorspace"]),
                     "color_range": ref.get("color_range", tags["color_range"]),
                     "chroma_sample_location": ref.get("chroma_location", tags["chroma_sample_location"])})
    print("colour tags: " + ", ".join(f"{k}={v}" for k, v in tags.items()))

    overlay = None
    if args.taps:
        print(f"taps: {args.taps}")
        taps = load_taps(args.taps, args.screen_width_pt)
        overlay = Overlay(taps, RING, geo.px_per_pt, geo.window_y0_pt, geo.crop[2], geo.crop[3])
        if overlay.first_frame is not None and (overlay.first_frame < 0 or overlay.last_frame >= total):
            print(f"  note: ring frames {overlay.first_frame}..{overlay.last_frame} extend past the clip "
                  f"0..{total - 1}; those frames are clipped")

    avatar_pop = None
    if getattr(args, "avatar_pop", None):
        print(f"avatar-pop: {args.avatar_pop}")
        avatar_pop = AvatarPopOverlay(args.avatar_pop, geo.px_per_pt, geo.window_y0_pt)

    island = None
    if args.island == "auto":
        island = detect_island(src.frame(geo.crop, start), geo.px_per_pt)
        print("island: " + (f"black pill at px x {island[0]}..{island[2]}, y {island[1]}..{island[3]} "
                            f"({(island[2]-island[0]+1)/geo.px_per_pt:.1f} x {(island[3]-island[1]+1)/geo.px_per_pt:.1f} pt) -> filled"
                            if island else "none detected in the status-bar band (nothing filled)"))
    elif args.island != "none":
        x, y, w_, h_ = (float(v) for v in args.island.split(","))
        p = geo.px_per_pt
        island = (int(x * p), int((y - geo.window_y0_pt) * p), int((x + w_) * p) - 1, int((y + h_ - geo.window_y0_pt) * p) - 1)
        print(f"island: given rect {args.island} pt -> px {island} -> filled")

    # Optional per-take edit on the native crop, before touch rings and downscaling.
    edit_frame = getattr(args, "edit_frame", None)
    def finished(i: int, frame: np.ndarray) -> np.ndarray:
        if edit_frame is not None:
            frame = edit_frame(src, geo, i, frame)
        if island is not None:
            fill_island(frame, island)
        if avatar_pop is not None:
            avatar_pop.apply(i, frame)
        if overlay is not None:
            overlay.apply(i, frame)
        return downscale(frame)

    # ---- loop dissolve (effects): the last N frames cross-fade linearly into the finished frame 0, the last one
    # being frame 0 itself (the old clips' post dissolve; with --seam force the seam is bit-identical)
    dissolve = max(0, int(args.dissolve_to_start or 0))
    if dissolve >= total:
        raise SystemExit(f"--dissolve-to-start {dissolve} does not fit {total} frames")
    plain = finished
    first_plain = plain(0, src.frame(geo.crop, start)) if dissolve else None

    def finished(i: int, frame: np.ndarray) -> np.ndarray:  # noqa: F811 (wraps the plain finish)
        out = plain(i, frame)
        if dissolve and i >= total - dissolve:
            w = (i - (total - dissolve) + 1) / dissolve
            out = np.clip(out.astype(np.float32) * (1.0 - w) + first_plain.astype(np.float32) * w + 0.5,
                          0, 255).astype(out.dtype)
        return out
    if dissolve:
        print(f"dissolve: output frames {total - dissolve}..{total - 1} fade into frame 0 (linear, {dissolve} frames)")

    # ---- seam pre-flight on the frames that will actually be encoded
    first = finished(0, src.frame(geo.crop, start))
    last = finished(total - 1, src.frame(geo.crop, start + total - 1))
    g0, g1 = grey(first), grey(last)
    seam_mean = float(np.abs(g0 - g1).mean()) / 255.0
    seam_bad = int((np.abs(g0 - g1) > 8).sum())
    if args.seam in ("check", "force"):
        verdict = "OK" if seam_mean <= SEAM_THRESHOLD else "FAIL"
        print(f"seam: first vs last mean abs grey diff = {seam_mean * 255:.3f}/255 "
              f"({seam_bad} px differ by >8) -> {verdict} (threshold {SEAM_THRESHOLD * 255:g}/255)")
        if seam_mean > SEAM_THRESHOLD and not args.allow_seam:
            raise SystemExit("seam check failed (the clip does not return to its first frame); "
                             "fix the trim or pass --allow-seam")
    else:
        print(f"seam: not checked (first vs last mean abs grey diff = {seam_mean * 255:.3f}/255)")

    # ---- encode
    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    force = args.seam == "force"
    body_frames = total - 1 if force else total
    body_path = out_path + ".body.mp4" if force else out_path
    cmd = encoder_cmd(body_path, args.crf, args.preset, tags)
    print("encoding: " + " ".join(cmd[1:]))
    with tempfile.TemporaryFile() as err:
        enc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err)
        n = 0
        try:
            for i, frame in enumerate(src.frames(geo.crop, start, body_frames)):
                enc.stdin.write(finished(i, frame).tobytes())
                n += 1
                if n % (FPS * 5) == 0:
                    print(f"  {n}/{body_frames} frames", flush=True)
        except BrokenPipeError:
            pass
        finally:
            try:
                enc.stdin.close()
            except Exception:
                pass
            enc.wait()
            err.seek(0)
            msg = err.read().decode(errors="replace").strip()
        if enc.returncode != 0 or n != body_frames:
            raise SystemExit(f"encoding failed after {n}/{body_frames} frames (ffmpeg exit {enc.returncode})\n{msg}")
        if msg:
            print("  ffmpeg: " + msg)
    if force:
        concat_seam(body_path, out_path)
        os.unlink(body_path)
        f0, fl = decode_yuv_frames(out_path, [0, total - 1])
        identical = np.array_equal(f0, fl)
        print(f"seam frame: last frame is a copy of the first -> decoded bit-identical: {identical}")
        if not identical:
            raise SystemExit("the seam frame did not decode identically to the first frame")
    vs = video_stream(probe(out_path, count_frames=True))
    nread = int(vs.get("nb_read_frames") or 0)
    print(f"wrote {out_path}: {vs['width']}x{vs['height']} {vs['r_frame_rate']} fps, {nread} frames, "
          f"{vs.get('pix_fmt')}, {vs.get('color_primaries')}/{vs.get('color_transfer')}/{vs.get('color_space')}")
    if nread != total:
        raise SystemExit(f"output has {nread} frames, expected {total}")
    return 0



# --------------------------------------------------------------------------
# compose (message_privacy): two takes joined by cube rotations
# --------------------------------------------------------------------------

def perspective_coeffs(dst_quad, src_quad):
    """PIL PERSPECTIVE coefficients mapping output (dst) points to input (src) points."""
    a = []
    b = []
    for (x, y), (u, v) in zip(dst_quad, src_quad):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b.extend([u, v])
    return np.linalg.solve(np.array(a, dtype=np.float64), np.array(b, dtype=np.float64)).tolist()


def ease_cubic_bezier(x1: float, y1: float, x2: float, y2: float, x: float) -> float:
    """Evaluate cubic-bezier(x1, y1, x2, y2) at normalized time x in [0, 1]."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(36):
        t = 0.5 * (lo + hi)
        u = 1.0 - t
        bx = 3.0 * u * u * t * x1 + 3.0 * u * t * t * x2 + t * t * t
        if bx < x:
            lo = t
        else:
            hi = t
    t = 0.5 * (lo + hi)
    u = 1.0 - t
    return 3.0 * u * u * t * y1 + 3.0 * u * t * t * y2 + t * t * t


_BACKDROP_CACHE: Dict[Tuple[int, int, Tuple[int, int, int], Tuple[int, int, int]], np.ndarray] = {}


def _studio_backdrop(w: int, h: int, center_rgb: Tuple[int, int, int], edge_rgb: Tuple[int, int, int]) -> np.ndarray:
    """Cached radial-vignette studio backdrop (float32 HxWx3 in 0..255)."""
    key = (w, h, center_rgb, edge_rgb)
    if key not in _BACKDROP_CACHE:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx - w * 0.5) / (w * 0.58)
        ny = (yy - h * 0.46) / (h * 0.62)
        r2 = np.clip(nx * nx + ny * ny, 0.0, 1.35)
        t = np.clip(np.sqrt(r2), 0.0, 1.0)[..., None]
        t = t * t * (3.0 - 2.0 * t)
        c0 = np.array(center_rgb, dtype=np.float32)[None, None, :]
        c1 = np.array(edge_rgb, dtype=np.float32)[None, None, :]
        _BACKDROP_CACHE[key] = c0 * (1.0 - t) + c1 * t
    return _BACKDROP_CACHE[key]


_CORNER_MASK_CACHE: Dict[Tuple[int, int, int], Tuple[np.ndarray, np.ndarray]] = {}


def _rounded_bezel_masks(w: int, h: int, radius: int) -> Tuple[np.ndarray, np.ndarray]:
    """Return (alpha_fill uint8, bezel_ring float32 0..1) for rounded phone display corners."""
    key = (w, h, radius)
    if key not in _CORNER_MASK_CACHE:
        if radius <= 1:
            _CORNER_MASK_CACHE[key] = (np.full((h, w), 255, dtype=np.uint8), np.zeros((h, w), dtype=np.float32))
        else:
            ss = 2
            m = Image.new("L", (w * ss, h * ss), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=radius * ss, fill=255)
            fill = np.asarray(m.resize((w, h), Image.LANCZOS), dtype=np.uint8)
            rim = Image.new("L", (w * ss, h * ss), 0)
            bw = max(2, int(round(2.4 * (w / 780.0)))) * ss
            ImageDraw.Draw(rim).rounded_rectangle((bw // 2, bw // 2, w * ss - 1 - bw // 2, h * ss - 1 - bw // 2),
                                                  radius=max(2, radius * ss - bw // 2), outline=255, width=bw)
            bezel = np.asarray(rim.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0
            _CORNER_MASK_CACHE[key] = (fill, bezel)
    return _CORNER_MASK_CACHE[key]


def _prepare_card_rgba(img: np.ndarray, brightness: float, radius: int, sheen_pos: Optional[float] = None,
                       sheen_strength: float = 0.0, bezel_strength: float = 0.0,
                       hinge_side: Optional[str] = None, hinge_ao: float = 0.0) -> Image.Image:
    """Shade a screen face with optional hinge AO, diagonal Fresnel glass sheen, rounded corners and glass bezel."""
    arr = img.astype(np.float32)
    h, w = arr.shape[:2]
    if brightness < 0.999:
        arr = arr * brightness
    if hinge_side and hinge_ao > 0.001:
        x = np.linspace(0.0, 1.0, w, dtype=np.float32)
        dist_edge = (1.0 - x) if hinge_side == "right" else x
        ao = 1.0 - hinge_ao * np.exp(-((dist_edge / 0.13) ** 1.6))
        arr = arr * ao[None, :, None]
    if sheen_pos is not None and sheen_strength > 0.002:
        xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        diag = xs * 0.82 + ys * 0.32 - sheen_pos
        band = np.exp(-((diag / 0.16) ** 2)) * sheen_strength
        arr = arr + (255.0 - arr) * band[..., None]
    fill, bezel = _rounded_bezel_masks(w, h, radius)
    if bezel_strength > 0.002:
        b = bezel[..., None] * bezel_strength
        rim_col = np.array([225.0, 236.0, 255.0], dtype=np.float32)
        arr = arr * (1.0 - b) + rim_col * b
    rgb = np.clip(arr + 0.5, 0, 255).astype(np.uint8)
    rgba = np.dstack([rgb, fill])
    return Image.fromarray(rgba, mode="RGBA")


def _cube_single(out_face: np.ndarray, in_face: np.ndarray, progress: float, direction: str) -> np.ndarray:
    """Single-instant render of a studio 3D cube rotation with pullback, hinge AO and specular sheen."""
    h, w = out_face.shape[:2]
    k = w / 780.0
    hw, hh = w / 2.0, h / 2.0
    dist = 3.1 * w
    pull = 0.18 * w * math.sin(math.pi * progress)
    z0 = dist + hw + pull
    theta = (math.pi / 2.0) * progress * (1.0 if direction == "left" else -1.0)
    c, s_ = math.cos(theta), math.sin(theta)

    def project(local):
        x, y, z = local
        xr = x * c + z * s_
        zr = -x * s_ + z * c
        zz = zr + z0
        return (xr * dist / zz + hw, y * dist / zz + hh), zr

    front = [(-hw, -hh, -hw), (hw, -hh, -hw), (hw, hh, -hw), (-hw, hh, -hw)]
    if direction == "left":
        side = [(hw, -hh, -hw), (hw, -hh, hw), (hw, hh, hw), (hw, hh, -hw)]
        out_hinge, in_hinge = "right", "left"
    else:
        side = [(-hw, -hh, hw), (-hw, -hh, -hw), (-hw, hh, -hw), (-hw, hh, hw)]
        out_hinge, in_hinge = "left", "right"

    is_light = float(out_face[:24].mean()) > 135.0 or float(in_face[:24].mean()) > 135.0
    bg = _studio_backdrop(w, h, (242, 245, 250), (222, 227, 236)) if is_light else _studio_backdrop(w, h, (24, 28, 42), (8, 10, 16))
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")
    src_rect = [(0, 0), (w, 0), (w, h), (0, h)]
    sin_p = math.sin(math.pi * progress)
    corner_r = int(round(22.0 * k * min(1.0, sin_p * 3.0)))
    ao = (0.09 if is_light else 0.15) * sin_p
    dim_k = 0.13 if is_light else 0.24
    out_bright = 1.0 - dim_k * abs(s_)
    in_bright = 1.0 - dim_k * abs(c)
    sheen_pos = -0.15 + 1.45 * progress

    faces = []
    for img, quad, bright, hside, sh_str in (
        (out_face, front, out_bright, out_hinge, 0.12 * sin_p),
        (in_face, side, in_bright, in_hinge, 0.16 * sin_p),
    ):
        pts = [project(p) for p in quad]
        q2 = [p for p, _ in pts]
        depth = sum(z for _, z in pts) / 4.0
        area = sum(q2[i][0] * q2[(i + 1) % 4][1] - q2[(i + 1) % 4][0] * q2[i][1] for i in range(4))
        if area <= 1.0:
            continue
        faces.append((depth, img, q2, bright, hside, sh_str))

    for depth, img, q2, bright, hside, sh_str in sorted(faces, key=lambda f: -f[0]):
        coeffs = perspective_coeffs(q2, src_rect)
        card = _prepare_card_rgba(img, bright, corner_r, sheen_pos=sheen_pos, sheen_strength=sh_str,
                                  bezel_strength=0.18 * sin_p, hinge_side=hside, hinge_ao=ao)
        face = card.transform((w, h), Image.PERSPECTIVE, coeffs, Image.BICUBIC, fillcolor=(0, 0, 0, 0))
        canvas.paste(face, (0, 0), face)
    return np.asarray(canvas, dtype=np.float32)


def cube_frame(out_face: np.ndarray, in_face: np.ndarray, progress: float, direction: str) -> np.ndarray:
    """V3 studio 3D cube rotation with camera pullback, hinge AO, specular sheen and creamy 7-tap motion blur."""
    if progress <= 0.001:
        return out_face.copy()
    if progress >= 0.999:
        return in_face.copy()
    if 0.05 < progress < 0.95:
        offsets = (-0.009, -0.006, -0.003, 0.0, 0.003, 0.006, 0.009)
        weights = (0.07, 0.13, 0.19, 0.22, 0.19, 0.13, 0.07)
        acc = np.zeros_like(out_face, dtype=np.float32)
        for d, wt in zip(offsets, weights):
            ps = max(0.0, min(1.0, progress + d))
            acc += _cube_single(out_face, in_face, ps, direction) * wt
        return np.clip(acc + 0.5, 0, 255).astype(np.uint8)
    return np.clip(_cube_single(out_face, in_face, progress, direction) + 0.5, 0, 255).astype(np.uint8)


def _flip_single(out_face: np.ndarray, in_face: np.ndarray, progress: float, direction: str) -> np.ndarray:
    """Single-instant render of a V3 broadcast-grade 3D tilted phone flip with rounded corners, bezel, spine & shadow."""
    h, w = out_face.shape[:2]
    k = w / 780.0
    hw, hh = w / 2.0, h / 2.0
    dist = 3.05 * w
    sin_p = math.sin(math.pi * progress)
    pull = 0.24 * w * (sin_p ** 1.15)
    z0 = dist + pull

    sgn = 1.0 if direction == "left" else -1.0
    yaw = math.pi * progress * sgn
    show_back = progress >= 0.5
    local_yaw = yaw - (math.pi * sgn) if show_back else yaw
    pitch = math.radians(13.0) * sin_p
    roll = math.radians(-4.0 * sgn) * math.sin(2.0 * math.pi * progress)

    cy, sy = math.cos(local_yaw), math.sin(local_yaw)
    cx, sx = math.cos(pitch), math.sin(pitch)
    cz, sz = math.cos(roll), math.sin(roll)

    def rotate_project(x: float, y: float, z: float) -> Tuple[float, float]:
        # Ry(local_yaw) -> Rx(pitch) -> Rz(roll)
        x1 = x * cy + z * sy
        y1 = y
        z1 = -x * sy + z * cy
        x2 = x1
        y2 = y1 * cx - z1 * sx
        z2 = y1 * sx + z1 * cx
        x3 = x2 * cz - y2 * sz
        y3 = x2 * sz + y2 * cz
        zz = z2 + z0
        return (x3 * dist / zz + hw, y3 * dist / zz + hh)

    is_light = float(out_face[:24].mean()) > 135.0 or float(in_face[:24].mean()) > 135.0
    bg = _studio_backdrop(w, h, (240, 243, 248), (218, 224, 235)) if is_light else _studio_backdrop(w, h, (30, 36, 54), (10, 13, 22))
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")

    # Soft studio shadow cast behind the tilted floating phone
    shadow_pad = 12.0 * k * sin_p
    sh_quad = [rotate_project(x, y, 28.0 * k) for (x, y) in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
    sh_pts = [(px + shadow_pad * 0.45 * sgn, py + shadow_pad * 1.35) for px, py in sh_quad]
    sh_im = Image.new("L", (w // 2, h // 2), 0)
    ImageDraw.Draw(sh_im).polygon([(px * 0.5, py * 0.5) for px, py in sh_pts], fill=int(round((68 if is_light else 135) * sin_p)))
    sh_im = sh_im.filter(ImageFilter.GaussianBlur(radius=max(2.0, 16.0 * k * sin_p))).resize((w, h), Image.BILINEAR)
    sh_np = np.asarray(sh_im, dtype=np.float32)[..., None] / 255.0
    canvas_np = np.asarray(canvas, dtype=np.float32) * (1.0 - sh_np * (0.45 if is_light else 0.72))
    canvas = Image.fromarray(np.clip(canvas_np, 0, 255).astype(np.uint8), mode="RGB")

    # Subtle 3D brushed titanium phone-edge spine visible near edge-on (0.36 < progress < 0.64)
    thick = 14.0 * k
    if 0.36 < progress < 0.64:
        edge_x = hw if (not show_back and sgn > 0) or (show_back and sgn < 0) else -hw
        spine_3d = [(edge_x, -hh * 0.96, -thick), (edge_x, -hh * 0.96, thick),
                    (edge_x, hh * 0.96, thick), (edge_x, hh * 0.96, -thick)]
        sp2 = [rotate_project(*p) for p in spine_3d]
        d = ImageDraw.Draw(canvas)
        d.polygon(sp2, fill=(138, 148, 174), outline=(210, 222, 245))

    quad = [(-hw, -hh, 0.0), (hw, -hh, 0.0), (hw, hh, 0.0), (-hw, hh, 0.0)]
    q2 = [rotate_project(*p) for p in quad]
    area = sum(q2[i][0] * q2[(i + 1) % 4][1] - q2[(i + 1) % 4][0] * q2[i][1] for i in range(4))
    if abs(area) > 6.0:
        src_rect = [(0, 0), (w, 0), (w, h), (0, h)]
        img = in_face if show_back else out_face
        bright = 0.78 + 0.22 * abs(cy)
        corner_r = int(round(52.0 * k * min(1.0, sin_p * 3.8)))
        sheen_pos = -0.25 + 1.65 * progress
        card = _prepare_card_rgba(img, bright, corner_r, sheen_pos=sheen_pos, sheen_strength=0.22 * (sin_p ** 1.3),
                                  bezel_strength=0.38 * min(1.0, sin_p * 3.0))
        coeffs = perspective_coeffs(q2, src_rect)
        face = card.transform((w, h), Image.PERSPECTIVE, coeffs, Image.BICUBIC, fillcolor=(0, 0, 0, 0))
        canvas.paste(face, (0, 0), face)
    return np.asarray(canvas, dtype=np.float32)


def flip_frame(out_face: np.ndarray, in_face: np.ndarray, progress: float, direction: str) -> np.ndarray:
    """V3 broadcast-grade 3D tilted phone flip with rounded corners, studio lighting & creamy 7-tap motion blur."""
    if progress <= 0.001:
        return out_face.copy()
    if progress >= 0.999:
        return in_face.copy()
    if 0.04 < progress < 0.96:
        offsets = (-0.0045, 0.0, 0.0045)
        weights = (0.24, 0.52, 0.24)
        acc = np.zeros_like(out_face, dtype=np.float32)
        for d, wt in zip(offsets, weights):
            ps = max(0.0, min(1.0, progress + d))
            acc += _flip_single(out_face, in_face, ps, direction) * wt
        return np.clip(acc + 0.5, 0, 255).astype(np.uint8)
    return np.clip(_flip_single(out_face, in_face, progress, direction) + 0.5, 0, 255).astype(np.uint8)


def _vblur_1d(arr: np.ndarray, radius_px: int) -> np.ndarray:
    """True continuous 1D vertical box-smoothed directional motion blur (zero stepped ghosting)."""
    if radius_px <= 0:
        return arr
    r = min(radius_px, 24)
    # 2-pass 1D vertical box filter = smooth tent-kernel directional motion blur
    out = arr.astype(np.float32)
    for _ in range(2):
        h = out.shape[0]
        pad = np.pad(out, ((r, r), (0, 0), (0, 0)), mode="edge")
        cs = np.pad(np.cumsum(pad, axis=0), ((1, 0), (0, 0), (0, 0)))
        out = (cs[2 * r + 1: 2 * r + 1 + h] - cs[:h]) / float(2 * r + 1)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def swap_frame(out_face: np.ndarray, in_face: np.ndarray, progress: float, k: float) -> np.ndarray:
    """V3 Apple-Keynote depth-parallax card swap with optical DOF blur, soft drop shadow & continuous vertical motion blur."""
    if progress <= 0.001:
        return out_face.copy()
    if progress >= 0.999:
        return in_face.copy()
    h, w = out_face.shape[:2]
    bg = _studio_backdrop(w, h, (20, 24, 34), (7, 9, 14))
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")
    radius = 46.0 * k

    def paste_card(face: np.ndarray, scale: float, top: float, dim: float, blur_r: float = 0.0,
                   drop_shadow: float = 0.0, vblur_px: int = 0) -> None:
        cw, ch = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        img = Image.fromarray(face).resize((cw, ch), Image.LANCZOS)
        if vblur_px > 0:
            img = Image.fromarray(_vblur_1d(np.asarray(img), vblur_px))
        if blur_r > 0.25:
            img = img.filter(ImageFilter.GaussianBlur(radius=blur_r))
        if dim > 0.001:
            img = Image.blend(img, Image.new("RGB", (cw, ch), (10, 12, 18)), dim)
        cr = int(round(radius * scale * min(1.0, (1.0 - scale) / 0.025 + (0.45 if top > 4.0 else 0.0))))
        if top > 1.0 or scale < 0.999:
            cr = max(cr, int(round(radius * scale)))
        mask = Image.new("L", (cw * 2, ch * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw * 2 - 1, ch * 2 - 1), radius=max(1, cr * 2), fill=255)
        mask = mask.resize((cw, ch), Image.LANCZOS)
        x0, y0 = (w - cw) // 2, int(round(top))
        if drop_shadow > 0.01:
            sh = Image.new("L", (w // 2, h // 2), 0)
            sh_r = max(1, int(round(cr * 0.5)))
            ImageDraw.Draw(sh).rounded_rectangle(
                (x0 * 0.5, (y0 - 8.0 * k) * 0.5, (x0 + cw) * 0.5, (y0 + ch) * 0.5),
                radius=sh_r, fill=int(round(190 * drop_shadow))
            )
            sh = sh.filter(ImageFilter.GaussianBlur(radius=max(2.0, 22.0 * k))).resize((w, h), Image.BILINEAR)
            sh_np = np.asarray(sh, dtype=np.float32)[..., None] / 255.0
            c_np = np.asarray(canvas, dtype=np.float32) * (1.0 - sh_np * 0.78)
            canvas.paste(Image.fromarray(np.clip(c_np, 0, 255).astype(np.uint8)))
        canvas.paste(img, (x0, y0), mask)

    small_out = 0.885
    small_in = 0.94
    shrink = min(1.0, progress / 0.44)
    e1 = ease_cubic_bezier(0.32, 0.0, 0.20, 1.0, shrink)
    paste_card(out_face, 1.0 - (1.0 - small_out) * e1, h * (1.0 - small_out) * 0.46 * e1,
               dim=0.52 * e1, blur_r=3.2 * k * e1)
    if progress > 0.16:
        rise = min(1.0, (progress - 0.16) / 0.54)
        e2 = ease_cubic_bezier(0.16, 1.0, 0.30, 1.0, rise)
        # Estimate normalized upward velocity for continuous directional motion blur
        rise_next = min(1.0, (progress + 0.012 - 0.16) / 0.54)
        vy = max(0.0, ease_cubic_bezier(0.16, 1.0, 0.30, 1.0, rise_next) - e2) / 0.012
        vblur = int(round(min(10.0 * k, vy * 3.8 * k)))
        grow = max(0.0, (progress - 0.64) / 0.36)
        e3 = ease_cubic_bezier(0.35, 0.0, 0.22, 1.0, grow)
        scale = small_in + (1.0 - small_in) * e3
        top = h * (1.0 - e2) + h * (1.0 - small_in) * 0.48 * (1.0 - e3) * e2
        # Suppress double status bar & double Dynamic Island while the incoming card slides upward over out_face:
        # fill the top ~54pt status strip of the rising card with its clean edge color until it reaches top.
        in_clean = in_face
        if e3 < 0.92:
            sb_h = min(h // 6, int(round(98.0 * k)))
            in_clean = in_face.copy()
            if sb_h > 2 and sb_h < h - 2:
                fill_row = in_clean[sb_h:sb_h + 1, :, :]
                blend_sb = max(0.0, min(1.0, (e3 - 0.35) / 0.57))
                in_clean[:sb_h] = (in_clean[:sb_h].astype(np.float32) * blend_sb + fill_row.astype(np.float32) * (1.0 - blend_sb)).astype(np.uint8)
        paste_card(in_clean, scale, top, dim=0.0, drop_shadow=min(1.0, rise * 1.6) * (1.0 - e3), vblur_px=vblur)
    return np.asarray(canvas, dtype=np.uint8)


def blur_morph_frame(out_face: np.ndarray, in_face: np.ndarray, u: float, k: float) -> np.ndarray:
    """V3 optical Gaussian focus-morph + subtle camera depth breathe (08_business_intro, zero blank boxes!)."""
    if u <= 0.001:
        return out_face.copy()
    if u >= 0.999:
        return in_face.copy()
    h, w = out_face.shape[:2]
    e = ease_cubic_bezier(0.45, 0.0, 0.55, 1.0, u)
    bell = math.sin(math.pi * u) ** 1.35

    def scaled_blurred(face: np.ndarray, scale: float, blur_r: float) -> np.ndarray:
        im = Image.fromarray(face)
        if abs(scale - 1.0) > 1e-4:
            if scale < 1.0:
                # Gently zoom out slightly while clamping edge color seamlessly via crop-pad
                cw, ch = int(round(w * scale)), int(round(h * scale))
                small = im.resize((cw, ch), Image.LANCZOS)
                bg_im = im.filter(ImageFilter.GaussianBlur(radius=max(4.0, 14.0 * k)))
                bg_im.paste(small, ((w - cw) // 2, (h - ch) // 2))
                im = bg_im
            else:
                # Zoom slightly in around card center (0.5, 0.48)
                crop_w = w / scale
                crop_h = h / scale
                x0 = (w - crop_w) * 0.5
                y0 = (h - crop_h) * 0.48
                im = im.transform((w, h), Image.AFFINE, (crop_w / w, 0.0, x0, 0.0, crop_h / h, y0), Image.BICUBIC)
        if blur_r > 0.25:
            im = im.filter(ImageFilter.GaussianBlur(radius=blur_r))
        return np.asarray(im, dtype=np.float32)

    s_out = 1.0 - 0.028 * e
    s_in = 1.028 - 0.028 * e
    b_out = 14.5 * k * bell * (0.45 + 0.55 * e)
    b_in = 14.5 * k * bell * (1.0 - 0.55 * e)

    a_out = scaled_blurred(out_face, s_out, b_out)
    a_in = scaled_blurred(in_face, s_in, b_in)
    blended = a_out * (1.0 - e) + a_in * e
    # Delicate luminous pearl glow lift at transition peak so pastel palettes stay radiant
    lift = 0.032 * (math.sin(math.pi * u) ** 2.0)
    blended = blended + (255.0 - blended) * lift
    return np.clip(blended + 0.5, 0, 255).astype(np.uint8)


_LOCK_GEO_CACHE: Dict[int, Optional[Tuple[float, float, float, Tuple[int, int, int], Optional[Tuple[int, int, int, int]]]]] = {}


def _detect_lock_bubble(frame: np.ndarray):
    """Auto-detect the white speech-bubble circle & Get Premium pill inside message_privacy_legacy's green card."""
    key = id(frame)
    if key in _LOCK_GEO_CACHE:
        return _LOCK_GEO_CACHE[key]
    h, w = frame.shape[:2]
    # Stay strictly above the subtitle text ("Subscribe to Premium...") on both iOS (bubble y=497..625) and Android
    y0, y1 = int(h * 0.28), int(h * 0.56)
    x0, x1 = int(w * 0.34), int(w * 0.66)
    roi = frame[y0:y1, x0:x1]
    white = (roi[..., 0] > 235) & (roi[..., 1] > 235) & (roi[..., 2] > 235)
    row_counts = white.sum(axis=1)
    max_rc = int(row_counts.max()) if row_counts.size else 0
    if max_rc < 24:
        _LOCK_GEO_CACHE[key] = None
        return None
    # Isolate ONLY the contiguous vertical band of the white speech-bubble circle around its widest row
    peak_r = int(np.argmax(row_counts))
    r_top = peak_r
    while r_top > 0 and row_counts[r_top - 1] >= max(6, max_rc * 0.12):
        r_top -= 1
    r_bot = peak_r
    while r_bot + 1 < len(row_counts) and row_counts[r_bot + 1] >= max(6, max_rc * 0.12):
        r_bot += 1
    band = white[r_top:r_bot + 1]
    ys, xs = np.nonzero(band)
    if len(xs) < 120:
        _LOCK_GEO_CACHE[key] = None
        return None
    cx = float(np.median(xs)) + x0
    cy = float(r_top + (r_bot - r_top) * 0.5) + y0
    # Exact circle radius = half of the circle diameter
    rad_h = float(r_bot - r_top) * 0.50
    rad_w = float(np.percentile(xs, 98) - np.percentile(xs, 2)) * 0.50
    rad = max(rad_h, rad_w) if rad_h > 10 else rad_w
    # Sample card green just outside the white circle
    sy = max(0, min(h - 1, int(round(cy - rad * 1.45))))
    sx = max(0, min(w - 1, int(round(cx))))
    green = tuple(int(v) for v in frame[sy, sx])
    # Auto-locate the darker green "Get Premium" pill strictly below the subtitle text
    py0 = max(0, min(h - 1, int(cy + rad * 3.10)))
    py1 = max(py0 + 1, min(h, int(cy + rad * 4.95)))
    px0 = max(0, min(w - 1, int(cx - rad * 2.5)))
    px1 = max(px0 + 1, min(w, int(cx + rad * 2.5)))
    btn = (px0, py0, px1, py1)
    res = (cx, cy, rad, green, btn)
    _LOCK_GEO_CACHE[key] = res
    return res


def lock_click_frame(base_frame: np.ndarray, local_idx: int, total_len: int, click_idx: int) -> np.ndarray:
    """V3 animated padlock shackle closing (🔓 -> 🔒) + subtle halo pulse + Get Premium shimmer (message_privacy_legacy)."""
    geo = _detect_lock_bubble(base_frame)
    if geo is None:
        return base_frame.copy()
    cx, cy, rad, green, btn = geo
    h, w = base_frame.shape[:2]
    out = base_frame.astype(np.float32).copy()

    # Compute lock shackle open fraction (1.0 = unlocked, 0.0 = locked) & spring bounce scale
    click_dur = 22.0
    if local_idx < click_idx:
        open_f = 1.0
        # Subtle organic alive breathing while unlocked so frames aren't static
        scale = 1.0 + 0.015 * math.sin(2.0 * math.pi * local_idx / 44.0)
        halo_u = -1.0
    elif local_idx < click_idx + click_dur:
        u = (local_idx - click_idx) / click_dur
        # Fast snappy close in first 65%, mechanical impact bounce in final 35%
        close_u = min(1.0, u / 0.62)
        open_f = 1.0 - ease_cubic_bezier(0.55, 0.0, 0.25, 1.0, close_u)
        if u > 0.55:
            bu = (u - 0.55) / 0.45
            scale = 1.0 + 0.13 * math.sin(bu * math.pi) * math.exp(-2.2 * bu)
        else:
            scale = 1.0 - 0.05 * math.sin(close_u * math.pi)
        halo_u = max(0.0, (u - 0.48) / 0.52) if u >= 0.48 else -1.0
    else:
        open_f = 0.0
        dt = local_idx - (click_idx + click_dur)
        if dt < 18:
            halo_u = 0.52 + 0.48 * (dt / 18.0)
        else:
            halo_u = -1.0
        # Gentle settled breathing micro-motion
        scale = 1.0 + 0.010 * math.sin(2.0 * math.pi * dt / 50.0)

    # Expanding soft white luminous ring pulse when the shackle clicks shut!
    if 0.0 <= halo_u < 1.0:
        hr = rad * (1.02 + 0.72 * ease_cubic_bezier(0.16, 1.0, 0.30, 1.0, halo_u))
        ha = (1.0 - halo_u) ** 1.6 * 0.46
        rw = max(2.0, rad * 0.11 * (1.0 - 0.5 * halo_u))
        x0 = max(0, int(cx - hr - rw - 4))
        x1 = min(w, int(cx + hr + rw + 4))
        y0 = max(0, int(cy - hr - rw - 4))
        y1 = min(h, int(cy + hr + rw + 4))
        if x1 > x0 and y1 > y0:
            xs = np.arange(x0, x1, dtype=np.float32) - cx
            ys = np.arange(y0, y1, dtype=np.float32) - cy
            rr = np.sqrt(xs[None, :] ** 2 + ys[:, None] ** 2)
            ring = np.exp(-((rr - hr) / max(1.5, rw)) ** 2) * ha
            out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - ring[..., None]) + 255.0 * ring[..., None]

    # Render ultra-crisp 4x supersampled vector padlock inside the white circle (cleanly replacing static lock)
    box_r = int(math.ceil(rad * 0.78))
    side = box_r * 2
    ss = 4
    S = side * ss
    c = S * 0.5
    R = rad * ss * scale

    patch = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    # Clean white interior mask over the original static lock glyph (radius 0.72 * rad keeps bubble outer silhouette untouched)
    mr = rad * 0.72 * ss
    d.ellipse((c - mr, c - mr, c + mr, c + mr), fill=(255, 255, 255, 255))

    # Padlock body (rounded rectangle centered slightly below bubble center)
    bw = R * 0.64
    bh = R * 0.50
    by0 = c - bh * 0.12
    by1 = by0 + bh
    bx0 = c - bw * 0.5
    bx1 = c + bw * 0.5
    body_r = R * 0.11
    col = (*green, 255)
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=body_r, fill=col)

    # Keyhole cutout in crisp white
    kh_r = R * 0.068
    kh_y = by0 + bh * 0.44
    d.ellipse((c - kh_r, kh_y - kh_r, c + kh_r, kh_y + kh_r), fill=(255, 255, 255, 255))
    d.rounded_rectangle((c - kh_r * 0.48, kh_y, c + kh_r * 0.48, by0 + bh * 0.76), radius=kh_r * 0.4, fill=(255, 255, 255, 255))

    # Animated U-shaped shackle (pivots open & lifts upward when unlocked, clicks solidly into body when locked!)
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_layer)
    sw = R * 0.40
    st = max(3, int(round(R * 0.095)))
    sx0, sx1 = c - sw * 0.5, c + sw * 0.5
    arch_top = by0 - R * 0.36
    # Draw smooth U arch (semicircle + vertical legs)
    sd.arc((sx0, arch_top, sx1, arch_top + sw), start=180, end=360, fill=col, width=st)
    leg_bot = by0 + R * 0.06
    # Left leg (slightly shorter when unlocked so it visibly clears the body!)
    left_bot = leg_bot - R * 0.12 * open_f
    sd.line((sx0 + st * 0.46, arch_top + sw * 0.5, sx0 + st * 0.46, left_bot), fill=col, width=st)
    # Right leg (anchor leg)
    sd.line((sx1 - st * 0.46, arch_top + sw * 0.5, sx1 - st * 0.46, leg_bot + R * 0.04), fill=col, width=st)
    # Rounded cap on left open tip
    if open_f > 0.05:
        cr_cap = st * 0.46
        sd.ellipse((sx0 + st * 0.46 - cr_cap, left_bot - cr_cap, sx0 + st * 0.46 + cr_cap, left_bot + cr_cap), fill=col)

    if open_f > 0.001:
        # Lift and pivot shackle cleanly around right-leg entry point
        pivot = (sx1 - st * 0.46, by0)
        lift_y = -R * 0.13 * open_f
        angle_deg = -22.0 * open_f
        sh_layer = sh_layer.rotate(angle_deg, resample=Image.BICUBIC, center=pivot, translate=(0, lift_y))

    # Composite shackle BEHIND body so the legs tuck seamlessly inside the lock body!
    sh_np = np.asarray(sh_layer, dtype=np.float32) / 255.0
    pt_np = np.asarray(patch, dtype=np.float32) / 255.0
    # Draw white circle -> shackle -> body (re-stamp body over shackle legs)
    comp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cd = ImageDraw.Draw(comp)
    cd.ellipse((c - mr, c - mr, c + mr, c + mr), fill=(255, 255, 255, 255))
    comp.alpha_composite(sh_layer)
    bd = ImageDraw.Draw(comp)
    bd.rounded_rectangle((bx0, by0, bx1, by1), radius=body_r, fill=col)
    bd.ellipse((c - kh_r, kh_y - kh_r, c + kh_r, kh_y + kh_r), fill=(255, 255, 255, 255))
    bd.rounded_rectangle((c - kh_r * 0.48, kh_y, c + kh_r * 0.48, by0 + bh * 0.76), radius=kh_r * 0.4, fill=(255, 255, 255, 255))

    down = comp.resize((side, side), Image.LANCZOS)
    d_np = np.asarray(down, dtype=np.float32)
    da = d_np[..., 3:4] / 255.0
    px0, py0 = int(round(cx)) - box_r, int(round(cy)) - box_r
    x0, y0 = max(0, px0), max(0, py0)
    x1, y1 = min(w, px0 + side), min(h, py0 + side)
    if x1 > x0 and y1 > y0:
        sub_a = da[y0 - py0:y1 - py0, x0 - px0:x1 - px0]
        sub_c = d_np[y0 - py0:y1 - py0, x0 - px0:x1 - px0, :3]
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - sub_a) + sub_c * sub_a

    # Subtle luminous glass shimmer sweeping across the "Get Premium" CTA button right after lock clicks shut!
    shimmer_start = click_idx + 12
    shimmer_dur = 38.0
    if btn is not None and shimmer_start <= local_idx < shimmer_start + shimmer_dur:
        su = (local_idx - shimmer_start) / shimmer_dur
        bx0_i, by0_i, bx1_i, by1_i = max(0, btn[0]), max(0, btn[1]), min(w, btn[2]), min(h, btn[3])
        if bx1_i > bx0_i and by1_i > by0_i:
            sub = out[by0_i:by1_i, bx0_i:bx1_i]
            # Restrict shimmer strictly to the darker green button pill pixels (darker than card green by >=10 luma)
            card_luma = 0.299 * green[0] + 0.587 * green[1] + 0.114 * green[2]
            sub_luma = 0.299 * sub[..., 0] + 0.587 * sub[..., 1] + 0.114 * sub[..., 2]
            pill_mask = ((sub_luma < card_luma - 6.0) & (sub[..., 1] > sub[..., 0] + 8.0)).astype(np.float32)
            # Soft feather pill mask slightly for silky edges
            pill_mask = np.asarray(Image.fromarray((pill_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.5)), dtype=np.float32) / 255.0
            bw_i = bx1_i - bx0_i
            bh_i = by1_i - by0_i
            xs = np.linspace(0.0, 1.0, bw_i, dtype=np.float32)[None, :]
            ys = np.linspace(0.0, 1.0, bh_i, dtype=np.float32)[:, None]
            sweep = xs - 0.25 * ys - (su * 1.6 - 0.35)
            glow = np.exp(-((sweep / 0.14) ** 2)) * pill_mask * 0.36 * math.sin(math.pi * su)
            out[by0_i:by1_i, bx0_i:bx1_i] = sub + (255.0 - sub) * glow[..., None]

    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def cmd_compose(args) -> int:
    """`--take NAME=path` (60 fps intermediates of the full screen, their frame i = clip frame i), `--timeline` a comma
    list of:
      - `NAME:a-b` (take NAME's own frames a..b)
      - `NAME@k:a-b` (its frame k held over a..b)
      - `lockclick:NAME@k:a-b:click_offset` (animated padlock click-shut over held frame k)
      - `cube|flip|swap|morph:FROM[@j]>TO[@k]:a-b:left|right|smooth` (FROM leaves, TO arrives)
    Writes a lossless RGB intermediate of the window (`--out`, FFV1) and merges takes' taps."""
    takes: Dict[str, FrameSource] = {}
    geos: Dict[str, Geometry] = {}
    for spec in args.take:
        name, path = spec.split("=", 1)
        takes[name] = open_source(path)
        geos[name] = resolve_geometry(takes[name], args.region, args.screen_width_pt)
        print(f"take {name}: {path} {takes[name].width}x{takes[name].height}, {takes[name].count} frames; {geos[name].describe()}")
    plan = []   # (a, b, kind, data)
    for item in args.timeline.split(","):
        item = item.strip()
        if item.startswith(("cube:", "swap:", "flip:", "morph:")):
            kind_prefix, faces, span, direction = item.split(":")
            src, dst = faces.split(">")
            hold = None
            src_hold = None
            if "@" in dst:
                dst, k = dst.split("@")
                hold = int(k)
            if "@" in src:
                src, k = src.split("@")
                src_hold = int(k)
            a, b = (int(v) for v in span.split("-"))
            plan.append((a, b, kind_prefix, (src, dst, hold, direction, src_hold)))
        elif item.startswith("lockclick:"):
            _, target, span, click_str = item.split(":")
            if "@" in target:
                name, k = target.split("@")
                k_val = int(k)
            else:
                name, k_val = target, None
            a, b = (int(v) for v in span.split("-"))
            plan.append((a, b, "lockclick", (name, k_val, int(click_str))))
        else:
            name, span = item.split(":")
            a, b = (int(v) for v in span.split("-"))
            if "@" in name:
                name, k = name.split("@")
                plan.append((a, b, "hold", (name, int(k))))
            else:
                plan.append((a, b, "take", name))
    plan.sort(key=lambda p: p[0])
    total = plan[-1][1] + 1
    covered = [False] * total
    for a, b, _, _ in plan:
        for i in range(a, b + 1):
            if covered[i]:
                raise SystemExit(f"timeline overlaps at frame {i}")
            covered[i] = True
    if not all(covered):
        raise SystemExit(f"timeline leaves frame {covered.index(False)} uncovered")
    w, h = geos[next(iter(geos))].crop[2], geos[next(iter(geos))].crop[3]
    out_path = os.path.abspath(args.out)
    cmd = [ffmpeg(), "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "bgr0", out_path]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache: Dict[Tuple[str, int], np.ndarray] = {}

    def frame(name: str, i: int) -> np.ndarray:
        key = (name, i)
        if key not in cache:
            src = takes[name]
            if i >= src.count:
                raise SystemExit(f"take {name} has {src.count} frames, the timeline wants frame {i}")
            cache[key] = src.frame(geos[name].crop, i)
        return cache[key]

    n = 0
    for a, b, kind, data in plan:
        if kind == "take":
            name = data
            for f in takes[name].frames(geos[name].crop, a, b - a + 1):
                enc.stdin.write(f.tobytes())
                n += 1
        elif kind == "hold":
            name, k = data
            held = frame(name, k).tobytes()
            for i in range(a, b + 1):
                enc.stdin.write(held)
                n += 1
            print(f"  hold {name}@{k} frames {a}..{b}", flush=True)
        elif kind == "lockclick":
            name, k_val, click_off = data
            base_f = frame(name, k_val if k_val is not None else a)
            span_len = b - a + 1
            for idx_local in range(span_len):
                f_in = base_f if k_val is not None else frame(name, a + idx_local)
                enc.stdin.write(lock_click_frame(f_in, idx_local, span_len, click_off).tobytes())
                n += 1
            print(f"  lockclick {name} frames {a}..{b} (click at local +{click_off} = clip f{a + click_off})", flush=True)
            cache.clear()
        else:
            src, dst, hold, direction, src_hold = data
            for i in range(a, b + 1):
                u = (i - a + 1) / (b - a + 2) if kind in ("flip", "swap", "morph") else (i - a) / max(1, (b - a))
                p = ease_cubic_bezier(0.32, 0.0, 0.22, 1.0, u) if kind == "flip" else ease_cubic_bezier(0.42, 0.0, 0.58, 1.0, u)
                outf = frame(src, src_hold if src_hold is not None else i)
                inf = frame(dst, hold if hold is not None else i)
                if kind == "swap":
                    enc.stdin.write(swap_frame(outf, inf, u, w / 780.0).tobytes())
                elif kind == "flip":
                    enc.stdin.write(flip_frame(outf, inf, p, direction).tobytes())
                elif kind == "morph":
                    enc.stdin.write(blur_morph_frame(outf, inf, u, w / 780.0).tobytes())
                else:
                    enc.stdin.write(cube_frame(outf, inf, p, direction).tobytes())
                n += 1
            print(f"  {kind} {src}{'@' + str(src_hold) if src_hold is not None else ''}>{dst}{'@' + str(hold) if hold is not None else ''} frames {a}..{b} ({direction})", flush=True)
            cache.clear()
    enc.stdin.close()
    enc.wait()
    print(f"wrote {out_path}: {n} frames {w}x{h} (window of the takes, FFV1 RGB)")
    if args.taps_out:
        merged = {"screen_width_pt": args.screen_width_pt, "taps": []}
        visible = {}
        for a, b, kind, data in plan:
            if kind == "take":
                visible.setdefault(data, []).append((a, b))
        for spec in args.taps or []:
            name, path = spec.split("=", 1)
            with open(path, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
            for t in doc.get("taps", []):
                fr = int(round(float(t["frame"]) if "frame" in t else float(t["t"]) * FPS))
                # a ring belongs to the clip when its touch lands in one of the take's own windows
                if any(a <= fr <= b for a, b in visible.get(name, [])):
                    merged["taps"].append(t)
                else:
                    print(f"  tap of take {name} at frame {fr} falls outside its windows - dropped")
        merged["taps"].sort(key=lambda t: float(t.get("t", 0)))
        with open(args.taps_out, "w", encoding="utf-8") as fh:
            json.dump(merged, fh, indent=2)
        print(f"wrote {args.taps_out}: {len(merged['taps'])} taps")
    return 0

# --------------------------------------------------------------------------
# verify
# --------------------------------------------------------------------------

def cmd_scene(args) -> int:
    """pm_noforwards' closing scene over a take (the old clips' After Effects comp): at `--start` a white flash, a still of the
    take (`--still`, the chat without messages) shrinks into a phone outline on a purple ground, the label decodes from
    pixel noise, it holds, and from `--zoom` to `--end` the outline zooms back with the live frames fading into it. Frames
    outside the scene pass through. The status bar stays white over the purple (keyed from `--status-frame`, a frame with
    white glyphs on a dark header). Writes a lossless window (`--out`, FFV1): then `finish --region top` on it."""
    src = open_source(args.inp)
    geo = resolve_geometry(src, args.region, args.screen_width_pt)
    w, h = geo.crop[2], geo.crop[3]
    k = w / 780.0
    px_per_pt = w / args.screen_width_pt
    # the card shows the screen below the window too: the scene's phone runs off the clip's bottom edge
    x, y, _, _ = geo.crop
    screen_h = min(src.height - y, int(round(h * 1.25)))
    # V5.3: Auto-locate the exact hidden-messages still frame in [args.still, args.still+45] (lowest mid-chat variance)
    # so pm_noforwards NEVER captures unredacted chat bubbles even if normalize_take shifts timing by +/-20 frames.
    best_still_idx = args.still
    best_std = 1e9
    scan_end = min(src.count - 1, args.still + 45)
    for idx in range(args.still, scan_end + 1, 2):
        cand = src.frame((x, y, w, h), idx)
        # Spatial per-channel std (NOT cross-channel RGB std, which is high on saturated pink/magenta wallpapers!)
        mid_std = float(cand[int(h * 0.22):int(h * 0.62)].astype(np.float32).std(axis=(0, 1)).mean())
        # Prefer the earliest frame within 0.3 of the global minimum so we never pick a late fade-in frame
        if mid_std < best_std - 0.3:
            best_std = mid_std
            best_still_idx = idx
    if best_still_idx != args.still:
        print(f"  scene auto-still: shifted {args.still} -> {best_still_idx} (empty-chat spatial_std={best_std:.1f})")
    still = src.frame((x, y, w, screen_h), best_still_idx).copy()
    # Keep the Dynamic Island pill intact per user decision (no island smearing).
    # the status bar's glyphs as alpha
    band_h = int(round(args.status_height * px_per_pt))
    band = src.frame(geo.crop, args.status_frame)[:band_h].astype(np.float32).mean(axis=2)
    base = float(np.median(band)) + 45.0
    status_alpha = np.clip((band - base) / max(1.0, 235.0 - base), 0.0, 1.0)[:, :, None]
    # V5 refined muted dark slate-purple studio backdrop (matching REF's restrained palette, no garish neon purple)
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    top = np.array([86.0, 76.0, 128.0], dtype=np.float32)[None, None, :]
    bottom = np.array([50.0, 48.0, 90.0], dtype=np.float32)[None, None, :]
    ground = top * (1.0 - yy[..., None]) + bottom * yy[..., None]
    halo_r2 = ((xx - 0.5) / 0.55) ** 2 + ((yy - 0.22) / 0.36) ** 2
    halo = np.exp(-halo_r2 * 1.55)[..., None] * np.array([22.0, 16.0, 36.0], dtype=np.float32)[None, None, :]
    vig_r2 = ((xx - 0.5) / 0.72) ** 2 + ((yy - 0.52) / 0.72) ** 2
    vig = np.clip(1.0 - 0.24 * np.maximum(0.0, vig_r2 - 0.28), 0.72, 1.0)[..., None]
    ground = np.clip((ground + halo) * vig, 0, 255)

    final_s = args.mock_scale * 0.92
    final_y = (args.mock_top + 18.0) * k

    def card_mask(cw: int, ch: int, radius: float) -> Image.Image:
        ss = 4
        m = Image.new("L", (cw * ss, ch * ss), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, cw * ss - 1, ch * ss - 1), radius=radius * ss, fill=255)
        return m.resize((cw, ch), Image.LANCZOS)

    def outline(cw: int, ch: int):
        """Crisp 4x supersampled glass-bezel phone frame around a card of cw x ch, at the mock's scale."""
        pad = int(34 * k)
        ss = 4
        o = int(13 * k) * ss
        W, H = (cw + 2 * pad) * ss, (ch + 2 * pad) * ss
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        lw = max(2, int(round(3.0 * k))) * ss
        l, t, r = pad * ss - o, pad * ss - o, W - pad * ss + o
        R = int(46 * k) * ss
        reach = int(68 * k) * ss
        d.arc((l, t, l + 2 * R, t + 2 * R), 180, 270, fill=178, width=lw)
        d.arc((r - 2 * R, t, r, t + 2 * R), 270, 360, fill=178, width=lw)
        d.line((l, t + R, l, t + R + reach), fill=178, width=lw)
        d.line((r - lw // 2, t + R, r - lw // 2, t + R + reach), fill=178, width=lw)
        d.line((l + R, t + lw // 2, l + R + reach, t + lw // 2), fill=178, width=lw)
        d.line((r - R - reach, t + lw // 2, r - R, t + lw // 2), fill=178, width=lw)
        cx = W // 2
        d.line((cx - int(26 * k) * ss, t + lw // 2, cx + int(26 * k) * ss, t + lw // 2), fill=185, width=lw)
        side = int(0.40 * h * final_s) * ss
        side_len = int(70 * k) * ss
        d.line((l, t + side, l, t + side + side_len), fill=165, width=lw)
        d.line((r - lw // 2, t + side, r - lw // 2, t + side + side_len), fill=165, width=lw)
        return im.resize((W // ss, H // ss), Image.LANCZOS), pad

    # the label: crossed camera + text (supports all 20 scripts including RTL Arabic/Persian, Devanagari Hindi, CJK/Korean via macOS CoreText)
    size = int(round(35 * k))
    icon = int(round(60 * k))
    gap = int(round(20 * k))

    def _render_label_text(text_str: str, font_px: int):
        needs_coretext = any(ord(ch) > 0x04FF for ch in text_str)
        if needs_coretext and sys.platform == "darwin":
            swift_code = r'''
import AppKit
import Foundation
let args = CommandLine.arguments
let text = args[1]
let size = CGFloat(Double(args[2]) ?? 70.0)
let outPath = args[3]
let font = NSFont.systemFont(ofSize: size, weight: .semibold)
let attrs: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: NSColor.white]
let astr = NSAttributedString(string: text, attributes: attrs)
let rect = astr.boundingRect(with: NSSize(width: 4000, height: 1000), options: [.usesLineFragmentOrigin, .usesFontLeading])
let w = max(2, Int(ceil(rect.width)) + 16)
let h = max(2, Int(ceil(rect.height)) + 16)
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
NSColor.clear.setFill()
NSRect(x: 0, y: 0, width: w, height: h).fill()
astr.draw(with: NSRect(x: 8 - rect.origin.x, y: 8 - rect.origin.y, width: rect.width + 8, height: rect.height + 8), options: [.usesLineFragmentOrigin, .usesFontLeading])
NSGraphicsContext.restoreGraphicsState()
if let png = rep.representation(using: .png, properties: [:]) {
    try png.write(to: URL(fileURLWithPath: outPath))
}
'''
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                tmp_png = tf.name
            try:
                subprocess.run(["/usr/bin/swift", "-module-cache-path", "/tmp/swift-cache", "-e", swift_code, text_str, str(font_px * 2), tmp_png],
                               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                rendered = Image.open(tmp_png).convert("RGBA")
                alpha_ch = rendered.split()[3]
                bbox = alpha_ch.getbbox() or (0, 0, rendered.width, rendered.height)
                cropped = alpha_ch.crop(bbox)
                return cropped.resize((max(1, cropped.width // 2), max(1, cropped.height // 2)), Image.LANCZOS)
            except Exception:
                pass
            finally:
                if os.path.exists(tmp_png):
                    os.unlink(tmp_png)
        font = None
        for path in ("/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/HelveticaNeue.ttc"):
            try:
                font = ImageFont.truetype(path, font_px)
                break
            except OSError:
                continue
        if font is None:
            font = load_font(font_px)
        probe_im = Image.new("L", (10, 10))
        tb = ImageDraw.Draw(probe_im).textbbox((0, 0), text_str, font=font)
        tw = max(1, tb[2] - tb[0])
        th = max(1, tb[3] - tb[1])
        t_im = Image.new("L", ((tw + 8) * 2, (th + 8) * 2), 0)
        big = ImageFont.truetype(font.path, font_px * 2) if hasattr(font, "path") else font
        ImageDraw.Draw(t_im).text((8 - tb[0] * 2, 8 - tb[1] * 2), text_str, font=big, fill=255)
        return t_im.resize((tw + 8, th + 8), Image.LANCZOS)

    def _render_blocked_camera_icon(px_size: int) -> Image.Image:
        """Render an authentic Telegram/SF-Symbol crossed camera glyph (`camera.fill` + crisp knockout gap +
        rounded diagonal slash) at 4x supersampling via AppKit/CoreGraphics."""
        s4 = max(64, int(px_size) * 4)
        if os.path.exists("/usr/bin/swift"):
            swift_icon = r'''
import AppKit
let args = CommandLine.arguments
let S = CGFloat(Double(args[1]) ?? 200.0)
let outPath = args[2]
let W = Int(ceil(S * 1.24))
let H = Int(ceil(S))
guard let rep = NSBitmapImageRep(
    bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H,
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
) else { exit(1) }
NSGraphicsContext.saveGraphicsState()
guard let gctx = NSGraphicsContext(bitmapImageRep: rep) else { exit(1) }
NSGraphicsContext.current = gctx
let ctx = gctx.cgContext
ctx.setAllowsAntialiasing(true)
ctx.setShouldAntialias(true)
ctx.clear(CGRect(x: 0, y: 0, width: W, height: H))

let cfg = NSImage.SymbolConfiguration(pointSize: S * 0.64, weight: .semibold)
if let sym = NSImage(systemSymbolName: "camera.fill", accessibilityDescription: nil)?.withSymbolConfiguration(cfg) {
    let sz = sym.size
    let rect = NSRect(x: (CGFloat(W) - sz.width) * 0.5, y: (CGFloat(H) - sz.height) * 0.5, width: sz.width, height: sz.height)
    sym.draw(in: rect)
    // Tint silhouette pure white while preserving alpha
    ctx.setBlendMode(.sourceIn)
    ctx.setFillColor(NSColor.white.cgColor)
    ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
}

// Flip to top-down coordinates for the diagonal knockout + slash
ctx.translateBy(x: 0, y: CGFloat(H))
ctx.scaleBy(x: 1, y: -1)
let stroke = S * 0.082
let slashStart = CGPoint(x: CGFloat(W) * 0.14, y: S * 0.11)
let slashEnd = CGPoint(x: CGFloat(W) * 0.86, y: S * 0.89)
ctx.saveGState()
ctx.setBlendMode(.clear)
ctx.setLineWidth(stroke * 2.25)
ctx.setLineCap(.round)
ctx.move(to: slashStart)
ctx.addLine(to: slashEnd)
ctx.strokePath()
ctx.restoreGState()

ctx.setBlendMode(.normal)
ctx.setStrokeColor(NSColor.white.cgColor)
ctx.setLineWidth(stroke)
ctx.setLineCap(.round)
ctx.move(to: slashStart)
ctx.addLine(to: slashEnd)
ctx.strokePath()

NSGraphicsContext.restoreGraphicsState()
if let png = rep.representation(using: .png, properties: [:]) {
    try png.write(to: URL(fileURLWithPath: outPath))
}
'''
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                tmp_png = tf.name
            try:
                subprocess.run(["/usr/bin/swift", "-module-cache-path", "/tmp/swift-cache", "-e", swift_icon, str(s4), tmp_png],
                               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                rendered = Image.open(tmp_png).convert("RGBA")
                alpha_ch = rendered.split()[3]
                out_w = max(1, int(round(px_size * 1.24)))
                return alpha_ch.resize((out_w, px_size), Image.LANCZOS)
            except Exception:
                pass
            finally:
                if os.path.exists(tmp_png):
                    os.unlink(tmp_png)
        # Clean PIL fallback (properly centered lens + knockout slash)
        w4, h4 = int(round(px_size * 1.18 * 4)), px_size * 4
        im = Image.new("L", (w4, h4), 0)
        d = ImageDraw.Draw(im)
        t4 = max(4, int(round(h4 * 0.088)))
        pad = int(round(w4 * 0.09))
        d.rounded_rectangle((pad, int(h4 * 0.23), w4 - pad, int(h4 * 0.86)), radius=int(h4 * 0.145), outline=255, width=t4)
        cx, cy, rr = w4 // 2, int(h4 * 0.56), int(h4 * 0.185)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=255, width=t4)
        d.line((pad + t4, int(h4 * 0.08), w4 - pad - t4, int(h4 * 0.92)), fill=0, width=int(t4 * 2.35))
        d.line((pad + t4, int(h4 * 0.08), w4 - pad - t4, int(h4 * 0.92)), fill=255, width=t4)
        return im.resize((max(1, int(round(px_size * 1.18))), px_size), Image.LANCZOS)

    text_mask = _render_label_text(args.label, size)
    icon_mask = _render_blocked_camera_icon(int(round(icon * 1.14)))
    is_rtl_label = any(0x0590 <= ord(ch) <= 0x08FF for ch in args.label)
    lw_ = icon_mask.width + gap + text_mask.width
    lh_ = max(icon_mask.height, text_mask.height) + 8
    label = Image.new("L", (lw_, lh_), 0)
    ix0 = (lw_ - icon_mask.width) if is_rtl_label else 0
    iy0 = (lh_ - icon_mask.height) // 2
    label.paste(icon_mask, (ix0, iy0))
    tx0 = 0 if is_rtl_label else (icon_mask.width + gap)
    ty0 = (lh_ - text_mask.height) // 2
    t_full = Image.new("L", (lw_, lh_), 0)
    t_full.paste(text_mask, (tx0, ty0))
    label = Image.fromarray(np.maximum(np.asarray(label), np.asarray(t_full)))
    label_np = np.asarray(label, dtype=np.float32) / 255.0
    label_x = (w - lw_) // 2
    label_y = int(round(args.label_y * k)) - lh_ // 2
    rng = np.random.RandomState(7)
    noise = rng.rand(lh_ // max(1, int(10 * k)) + 2, lw_ // max(1, int(10 * k)) + 2)

    def label_at(f: int) -> np.ndarray:
        if f < args.start + 4:
            return np.zeros_like(label_np)
        u = min(1.0, (f - (args.start + 4)) / 26.0)
        if u >= 1.0:
            return label_np
        block = max(1, int(round((1.0 - u) * (1.0 - u) * 16 * k)) + 1)
        sw, sh = max(1, lw_ // block), max(1, lh_ // block)
        small = np.asarray(label.resize((sw, sh), Image.BILINEAR), dtype=np.float32) / 255.0
        small = (small > 0.25).astype(np.float32)
        keep = Image.fromarray((noise * 255).astype(np.uint8)).resize((sw, sh), Image.NEAREST)
        small = small * (np.asarray(keep, dtype=np.float32) / 255.0 < u * 1.4)
        return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((lw_, lh_), Image.NEAREST), dtype=np.float32) / 255.0

    out_path = os.path.abspath(args.out)
    cmd = [ffmpeg(), "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "bgr0", out_path]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = 0
    total = args.frames if args.frames else src.count
    still_im = Image.fromarray(still)
    # Precompute base outline once (faster and cleaner than rebuilding every frame)
    base_oimg, base_pad = outline(int(round(w * final_s)), int(round(screen_h * final_s)))
    # Precompute soft shadow behind label for crisp legibility over studio glow
    label_shadow = np.asarray(label.filter(ImageFilter.GaussianBlur(radius=max(1.5, 4.5 * k))), dtype=np.float32) / 255.0

    for f, live in enumerate(src.frames(geo.crop, 0, total)):
        if f < args.start or f >= args.end:
            enc.stdin.write(live.tobytes())
            n += 1
            continue
        if f < args.start + 38:
            u = (f - args.start) / 38.0
            # Snappy spring-out settle into phone showcase frame (subtle 1.2% damped bounce)
            e = ease_cubic_bezier(0.18, 0.92, 0.22, 1.0, u)
            bounce = -0.008 * math.sin(min(1.0, max(0.0, (u - 0.55) / 0.45)) * math.pi) if u > 0.55 else 0.0
            s = 0.97 + (final_s - 0.97) * e + bounce
            y = 0.010 * h + (final_y - 0.010 * h) * e
            live_mix = 0.0
            shadow_str = min(1.0, u * 2.2)
        elif f < args.zoom:
            # Gentle imperceptible studio hover breathe so held scene stays rich & alive
            breathe = 0.0022 * math.sin(2.0 * math.pi * (f - (args.start + 38)) / 90.0)
            s, y, live_mix = final_s + breathe, final_y - breathe * h * 0.15, 0.0
            shadow_str = 1.0
        else:
            u = (f - args.zoom) / float(args.end - args.zoom)
            e = ease_cubic_bezier(0.38, 0.0, 0.18, 1.0, u)
            s = final_s + (1.0 - final_s) * e
            y = final_y * (1.0 - e)
            # V5.3: Keep screenshot preview 100% redacted (blank wallpaper) through f750 while "Screenshot Blocked" is visible;
            # fade live messages smoothly back in only during the final zoom-out back to full-screen chat.
            live_mix = max(0.0, min(1.0, (u - 0.45) / 0.45))
            shadow_str = max(0.0, 1.0 - u * 1.4)

        canvas_np = ground.copy()
        cw, ch = int(round(w * s)), int(round(screen_h * s))
        x0, y0 = (w - cw) // 2, int(round(y))
        cr = 44.0 * k * s / final_s * 0.72

        # Multi-layer feathered ambient drop shadow behind the floating phone card
        if shadow_str > 0.01:
            sh = Image.new("L", (w // 2, h // 2), 0)
            ImageDraw.Draw(sh).rounded_rectangle(
                (x0 * 0.5, (y0 + 18.0 * k) * 0.5, (x0 + cw) * 0.5, (y0 + ch + 18.0 * k) * 0.5),
                radius=max(2, int(round(cr * 0.5))),
                fill=int(round(195 * shadow_str))
            )
            sh = sh.filter(ImageFilter.GaussianBlur(radius=max(3.0, 24.0 * k))).resize((w, h), Image.BILINEAR)
            sh_np = np.asarray(sh, dtype=np.float32)[..., None] / 255.0
            canvas_np = canvas_np * (1.0 - sh_np * 0.62)

        canvas = Image.fromarray(np.uint8(np.clip(canvas_np, 0, 255)))
        if live_mix == 0.0:
            content = still_im
        else:
            content = Image.blend(still_im, Image.fromarray(np.vstack([live, still[h:]])), live_mix)
        card = content.resize((cw, ch), Image.LANCZOS)
        cmask = card_mask(cw, ch, cr)
        canvas.paste(card, (x0, y0), cmask)

        oimg, pad = base_oimg, base_pad
        if abs(s - final_s) > 1e-4:
            ratio = s / final_s
            oimg = base_oimg.resize((max(1, int(round(base_oimg.width * ratio))), max(1, int(round(base_oimg.height * ratio)))), Image.LANCZOS)
            pad = int(round(base_pad * ratio))
        white = Image.new("L", oimg.size, 255)
        canvas.paste(Image.merge("RGB", (white, white, white)), (x0 - pad, y0 - pad), oimg)

        out = np.asarray(canvas, dtype=np.float32).copy()
        la = label_at(f)
        fade = 1.0 if f < args.zoom else max(0.0, 1.0 - (f - args.zoom) / 10.0)
        if fade > 0.001:
            region = out[label_y:label_y + lh_, label_x:label_x + lw_]
            # Soft dark drop shadow under icon & text for razor clarity
            ls_alpha = (label_shadow * float(la.max()) * fade * 0.34)[:, :, None]
            region[:] = region * (1.0 - ls_alpha)
            region[:] = region * (1.0 - la[:, :, None] * fade) + 255.0 * la[:, :, None] * fade
        sb = fade if f >= args.zoom else 1.0
        if y0 > 0 or f < args.zoom:
            out[:band_h] = out[:band_h] * (1.0 - status_alpha * sb) + 255.0 * status_alpha * sb
        # Snappy 2-frame photographic camera shutter flash with crisp exponential decay
        if f < args.start + 6:
            dt = f - args.start
            white_a = 1.0 if dt <= 1 else math.exp(-0.72 * (dt - 1))
            mask = np.asarray(cmask, dtype=np.float32)[:, :, None] / 255.0 * white_a
            sub = out[y0:y0 + ch, x0:x0 + cw]
            sub[:] = sub * (1.0 - mask[: sub.shape[0]]) + 255.0 * mask[: sub.shape[0]]
        enc.stdin.write(np.uint8(np.clip(out, 0, 255)).tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    print(f"wrote {out_path}: {w}x{h}, {n} frames; scene {args.start}..{args.end - 1}, still {args.still}, status keyed from {args.status_frame}")
    return 0


def load_font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def decode_stream(path: str, vf: str, pix_fmt: str, w: int, h: int, bpp: float) -> Iterator[np.ndarray]:
    cmd = [ffmpeg(), "-v", "error", "-nostdin", "-i", path, "-map", "0:v:0", "-an", "-sn", "-dn",
           *passthrough_flags(), "-vf", vf, "-f", "rawvideo", "-pix_fmt", pix_fmt, "-"]
    nbytes = int(w * h * bpp)
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err)
        try:
            while True:
                data = read_exact(proc.stdout, nbytes)
                if len(data) < nbytes:
                    break
                yield np.frombuffer(data, dtype=np.uint8)
        finally:
            proc.stdout.close()
            proc.wait()
        if proc.returncode != 0:
            err.seek(0)
            raise SystemExit(f"ffmpeg failed decoding {path} ({vf}): " + err.read().decode(errors="replace").strip())


def cmd_verify(args) -> int:
    path = args.inp
    info = probe(path, count_frames=True)
    vs = video_stream(info)
    streams = info.get("streams", [])
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    w, h = int(vs["width"]), int(vs["height"])
    nframes = int(vs.get("nb_read_frames") or 0)
    nb_container = int(vs.get("nb_frames") or 0)
    duration = float(vs.get("duration") or info.get("format", {}).get("duration") or 0.0)
    rfr, afr = vs.get("r_frame_rate", ""), vs.get("avg_frame_rate", "")
    tags = (vs.get("color_primaries"), vs.get("color_transfer"), vs.get("color_space"), vs.get("color_range"))
    capture = args.region is not None

    print(f"file: {path}")
    print(f"  {w}x{h}  r_frame_rate {rfr}  avg_frame_rate {afr}  frames {nframes} (container says {nb_container})"
          f"  duration {duration:.4f} s  codec {vs.get('codec_name')} {vs.get('profile')}@{vs.get('level')}")
    print(f"  pix_fmt {vs.get('pix_fmt')}  colour primaries/trc/matrix/range = {tags}  "
          f"chroma {vs.get('chroma_location')}  audio streams: {len(audio)}  total streams: {len(streams)}")

    checks: List[Tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str, hard: bool = True):
        checks.append((name, ok or not hard, detail if hard else detail + " (info)"))
        print(f"  [{'PASS' if ok else ('FAIL' if hard else 'INFO')}] {name}: {detail}")

    print("checks:")
    check("r_frame_rate", rfr == f"{FPS}/1", f"{rfr} (must be {FPS}/1)")
    check("avg_frame_rate", abs(parse_rate(afr) - FPS) < 1e-6, afr)
    check("frame count", nframes == int(round(duration * FPS)) and nframes >= 2,
          f"{nframes} frames, duration {duration:.4f} s -> {duration * FPS:.2f} frame slots")
    if not capture:
        check("size", (w, h) == (OUT_W, OUT_H), f"{w}x{h} (must be {OUT_W}x{OUT_H})")
        check("pix_fmt", vs.get("pix_fmt") == "yuv420p", str(vs.get("pix_fmt")))
        check("codec", vs.get("codec_name") == "h264", f"{vs.get('codec_name')} {vs.get('profile')} level {vs.get('level')}")
        check("colour tags", tags == ("bt709", "bt709", "bt709", "tv"), f"{tags} (must be bt709/bt709/bt709/tv)")
        check("no audio", len(audio) == 0, f"{len(audio)} audio streams")
        check("single stream", len(streams) == 1, f"{len(streams)} streams")

    # ---- crop for captures (convert to RGB first: a crop on yuv420p would round the
    #      odd window height down to the chroma grid)
    crop_vf = ""
    crop = (0, 0, w, h)
    if capture:
        class _S:  # minimal source description for resolve_geometry
            width, height = w, h
        geo = resolve_geometry(_S, args.region, args.screen_width_pt)
        crop = geo.crop
        crop_vf = f"format=rgb24,crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},"
        print(f"  analysing window: {geo.describe()}")

    # ---- motion profile on a 640-wide grey copy
    gw = 640
    gh = int(round(crop[3] * gw / crop[2])) // 2 * 2
    diffs: List[float] = []
    peaks: List[float] = []   # the largest 8x8-block mean of |frame - previous|, grey levels: how strong the change is where it is strongest
    blocks: List[np.ndarray] = []   # per step: the 8x8-block means (kept for the tap-ring rule and the glitch test below)
    skips: List[np.ndarray] = []    # skips[j]: the 8x8-block means of |frame j+2 - frame j| (the single-frame glitch test)
    prev = prev2 = None
    bh8, bw8 = gh // 8, gw // 8
    for raw in decode_stream(path, crop_vf + f"scale={gw}:{gh}:flags=area,format=gray", "gray", gw, gh, 1):
        g = raw.reshape(gh, gw).astype(np.int16)
        if prev is not None:
            ad = np.abs(g - prev)
            diffs.append(float(ad.mean()) * 1000.0)
            bm = ad[:bh8 * 8, :bw8 * 8].reshape(bh8, 8, bw8, 8).mean(axis=(1, 3))
            peaks.append(float(bm.max()))
            blocks.append(bm.astype(np.float16))
        if prev2 is not None:
            skips.append(np.abs(g - prev2)[:bh8 * 8, :bw8 * 8].reshape(bh8, 8, bw8, 8).mean(axis=(1, 3)).astype(np.float16))
        prev2, prev = prev, g
    n_decoded = len(diffs) + 1
    check("decoded frame count", n_decoded == nframes, f"{n_decoded} decoded vs {nframes} counted")

    # A hold counts only inside motion one can see: both neighbouring steps must change some 8x8 block by at least
    # FAINT_PEAK grey levels. A press ripple's fade-out on Android runs through ~18 grey levels in ~45 frames (the
    # app's own steps are 1-2 levels, 3-7 capture frames apart at 5x; a clip frame is every 5th capture frame, so
    # some clip steps carry no level at all and their neighbours 2-4 levels, 3.1-4.9 in the strongest block of the
    # delivered file). Equal frames are part of such a fade by arithmetic, not dropped pictures: the mean test alone
    # read them as holds, which is why the ripples had been switched off (stage 2, DECISIONS 5). Such frames are
    # listed, not failed. 6 levels = 2.4 % of the range per frame; any moving edge changes its blocks by tens.
    FAINT_PEAK = 6.0
    # The composited tap ring lands on frame T-1 and is held unchanged on T, the touch-down frame (the old clips' ring);
    # the app answers the touch one frame later. Frame T therefore equals T-1 whenever nothing else moves, between the
    # ring's last approach step and the app's reaction: with --taps such a frame is listed, not counted, when the step
    # before it changed nothing outside the ring's box (48 pt around the touch point).
    ring_taps = []
    if getattr(args, "taps", None) and not capture:
        ring_taps = [t for t in load_taps(args.taps, args.screen_width_pt) if t.kind == "tap"]

    def ring_only(step: int, tap) -> bool:
        ys, xs = np.nonzero(blocks[step] >= 2.0)
        if len(xs) == 0:
            return True
        k = gw / float(args.screen_width_pt)
        cx, cy, r = tap.x_pt * k, tap.y_pt * k, 48.0 * k + 8.0
        return xs.min() * 8 >= cx - r and xs.max() * 8 + 8 <= cx + r and ys.min() * 8 >= cy - r and ys.max() * 8 + 8 <= cy + r

    holds, repeats, soft, faint, ring_holds = [], [], [], [], []
    for i in range(1, len(diffs) - 1):      # diffs[i] = frame i+1 vs frame i
        a, b, c = diffs[i - 1], diffs[i], diffs[i + 1]
        f = i + 1
        visible = min(peaks[i - 1], peaks[i + 1]) >= FAINT_PEAK
        if (b <= 10 and a >= 30 and c >= 30) or (b < 20 and a > 100 and c > 100):
            if visible and any(t.frame == f and ring_only(i - 1, t) for t in ring_taps):
                ring_holds.append((f, a, b, c))
                continue
            (holds if visible else faint).append((f, a, b, c))
        if b == 0 and a >= 30 and c >= 30:
            if visible:
                repeats.append((f, a, b, c))
        elif b == 0 and a >= 1 and c >= 1:
            soft.append((f, a, b, c))
    if ring_holds:
        print(f"  note: {len(ring_holds)} touch-down frames where only the tap ring had moved before (the ring is held on its touch-down "
              f"frame, the app answers on the next; not counted as holds): " + ", ".join(f"f{f} ({a:.0f}|{b:.0f}|{c:.0f})" for f, a, b, c in ring_holds[:30]))
    if faint:
        print(f"  note: {len(faint)} equal frames inside faint fades (no 8x8 block changes by {FAINT_PEAK:g}+ levels around them; "
              f"not counted as holds): " + ", ".join(f"f{f}" for f, _, _, _ in faint[:30]))
    moving = sum(1 for d in diffs if d >= 30)
    print(f"  motion: {len(diffs)} frame pairs, {moving} with diff >= 30 (x1000), max {max(diffs) if diffs else 0:.0f}, "
          f"mean {np.mean(diffs) if diffs else 0:.1f}")
    check("holds in motion", not holds,
          f"{len(holds)}" + ("" if not holds else ": " + ", ".join(f"f{f} ({a:.0f}|{b:.0f}|{c:.0f})" for f, a, b, c in holds[:20])))
    check("repeated frames in motion", not repeats,
          f"{len(repeats)}" + ("" if not repeats else ": " + ", ".join(f"f{f} ({a:.0f}|{b:.0f}|{c:.0f})" for f, a, b, c in repeats[:20])))
    # ---- single-frame glitches (stage 2, DECISIONS 41: todo.android f521/f528/f539). The emulator's VP9 recorder starves
    # every 12th captured frame while the whole screen changes (the dust): ~12 KB instead of ~150 KB, and that frame turns
    # blocky everywhere, still parts and status bar included, with the encoder's tile columns as vertical stripes, for one
    # frame. The hold/repeat tests look for frames that change too little and never see it. An 8x8 block counts when it is
    # still before and after frame f (f-2 -> f-1, f-1 -> f+1 and f+1 -> f+2 each within 1.5 grey levels) and frame f is off
    # from both neighbours by 4+ levels. Motion is not still before and after; a list or text scrolling by its row pitch
    # over two frames can be: on 94 clean delivered clips (review-2026-11-05 and -11-13, measured 2026-11-14) such frames
    # reach 5.3 % of the frame at 4-31 levels (11_quick_replies.ios) and 7.0 % at any level (07_advanced_chat_management
    # .android). The starved frames of the dust: 10-29 %; milder ones (30_gifts.android f281/f284/f287, confetti) 6-8 %,
    # so frames from 60 % of a limit up are listed to be looked at.
    GLITCH_STILL, GLITCH_STEP, GLITCH_LOW_MAX = 1.5, 4.0, 32.0
    GLITCH_LOW, GLITCH_ANY = 0.07, 0.15
    allowed = set(getattr(args, "allow_glitch", None) or [])
    glitches, near, top = [], [], [0.0, 0.0]
    for f in range(1, len(blocks)):       # blocks[f-1] = |f - (f-1)|, blocks[f] = |(f+1) - f|, skips[f-1] = |(f+1) - (f-1)|
        still = skips[f - 1] <= GLITCH_STILL
        if f >= 2:
            still &= blocks[f - 2] <= GLITCH_STILL
        if f + 1 < len(blocks):
            still &= blocks[f + 1] <= GLITCH_STILL
        off = np.minimum(blocks[f - 1], blocks[f])
        hit = still & (off >= GLITCH_STEP)
        low = float((hit & (off < GLITCH_LOW_MAX)).mean())
        anyl = float(hit.mean())
        top = [max(top[0], low), max(top[1], anyl)]
        if (low >= GLITCH_LOW or anyl >= GLITCH_ANY) and f not in allowed:
            glitches.append((f, low, anyl))
        elif low >= 0.6 * GLITCH_LOW or anyl >= 0.6 * GLITCH_ANY:
            near.append((f, low, anyl))
    check("single-frame glitches", not glitches,
          f"{len(glitches)}" + ("" if not glitches else ": " + ", ".join(f"f{f} ({lo:.3f}|{an:.3f})" for f, lo, an in glitches[:20]))
          + f"; max share of the frame off for one frame {top[0]:.3f} at 4-31 levels (fail >= {GLITCH_LOW:g}), {top[1]:.3f} at any"
          + f" (fail >= {GLITCH_ANY:g})")
    if near:
        check("frames near the single-frame glitch limits (look at them)", False,
              f"{len(near)}: " + ", ".join(f"f{f} ({lo:.3f}|{an:.3f})" for f, lo, an in near[:20]), hard=False)
    if soft:
        check("identical frames between slight motion", False,
              f"{len(soft)}: " + ", ".join(f"f{f} ({a:.0f}|{b:.0f}|{c:.0f})" for f, a, b, c in soft[:20]), hard=False)
    if args.profile:
        print("  per-frame diff x1000 (frame:diff):")
        line = []
        for i, d in enumerate(diffs):
            line.append(f"{i + 1}:{d:.0f}")
            if len(line) == 20:
                print("    " + " ".join(line))
                line = []
        if line:
            print("    " + " ".join(line))

    # ---- seam
    if nframes >= 2:
        f0, fl = decode_yuv_frames(path, [0, nframes - 1]) if not capture else (None, None)
        if capture:
            frames = list(decode_stream(path, crop_vf + f"select=eq(n\\,0)+eq(n\\,{nframes - 1}),format=gray",
                                        "gray", crop[2], crop[3], 1))
            if len(frames) != 2:
                raise SystemExit(f"expected 2 seam frames, decoded {len(frames)}")
            y0, y1 = frames[0].astype(np.int16), frames[1].astype(np.int16)
            identical = bool(np.array_equal(y0, y1))
        else:
            y0, y1 = luma_plane(f0, w, h).astype(np.int16), luma_plane(fl, w, h).astype(np.int16)
            identical = bool(np.array_equal(f0, fl))
        d = np.abs(y0 - y1)
        seam_mean = float(d.mean())
        seam_bad = int((d > 8).sum())
        detail = (f"mean abs luma diff {seam_mean:.4f}/255, {seam_bad} px differ by >8, "
                  f"{'bit-identical' if identical else 'not identical'}")
        if args.loop:
            check("loop seam (first == last)", identical, detail)
        else:
            check("seam", seam_mean <= SEAM_THRESHOLD * 255, detail, hard=False)

    # ---- status bar of frame 0 (stage-2 gate; --status-bar ios | android)
    if getattr(args, "status_bar", None) and not capture and nframes >= 1:
        y0 = luma_plane(decode_yuv_frames(path, [0])[0], w, h).astype(np.int16)
        k = w / 780.0
        if args.status_bar == "ios":
            # the four cellular bars sit left of the Wi-Fi glyph: x 526..592, y 26..82 of a 780-wide frame
            band = y0[int(26 * k):int(82 * k), int(526 * k):int(592 * k)]
            bg = int(np.median(band))
            cols = (np.abs(band - bg) > 70).sum(axis=0) >= max(2, int(3 * k))
            runs, heights, x = 0, [], 0
            while x < len(cols):
                if cols[x]:
                    x1 = x
                    while x1 < len(cols) and cols[x1]:
                        x1 += 1
                    runs += 1
                    heights.append(int((np.abs(band[:, x:x1] - bg) > 70).any(axis=1).sum()))
                    x = x1
                else:
                    x += 1
            check("status bar: 4 cellular bars on frame 0", runs == 4 and heights == sorted(heights),
                  f"{runs} bars, heights {heights} px (iOS; 3 = the leftmost bar lost, e.g. to an island fill)")
        else:
            # Android: no black screen-corner masks and no camera cutout fill (SystemUI ScreenDecorations off)
            # (video-range black is 16; a mask = a black corner block beside a non-black bar)
            c = int(6 * k)
            corners = [int(y0[:c, :c].max()), int(y0[:c, -c:].max())]
            bar = float(y0[:c, int(80 * k):int(300 * k)].mean())
            masked = max(corners) <= 24 and bar > 40
            hole = y0[int(48 * k):int(108 * k), int(360 * k):int(420 * k)]
            hole_dark = float((hole <= 24).mean())
            cut = hole_dark > 0.5 and bar > 40
            check("status bar: no corner masks, no camera cutout on frame 0", not masked and not cut,
                  f"top corner luma max {corners} vs bar {bar:.0f}, dark share at the cutout {hole_dark:.2f} "
                  f"(Android; see emu_up.sh no_decorations)")

    # ---- status bar on every frame (stage-2 gate, --status-bar ios | android): its glyphs never change for one frame.
    # Not a comparison with frame 0: the glyphs legitimately turn dark under a light sheet (todo.android f33-f259, an
    # animated cross-fade), vanish on a white page (06_profile_badge.android f127) or turn white over a dark modal
    # (09_business_links.ios f84-f197), and content scrolls under them (todo.android f480). Glyph-core pixels: inside the
    # clock and icon boxes, pixels 30+ levels off their 7x7 mean with the same sign in f-1 and f+1, and still around f
    # (f-2 -> f-1, f-1 -> f+1, f+1 -> f+2 within 8 levels); frame f fails when 35 %+ of them (of at least 200) are 24+ levels
    # off both neighbours. Starved frames: 45-51 % (todo.android f521/f528/f539, 14_ai_compose.android f1106); clean
    # delivered clips: at most 11 % (review-2026-11-13) and 26 % (19_translations.android of 11-05: a banner over the bar).
    if getattr(args, "status_bar", None) and not capture and nframes >= 3:
        boxes = {"ios": ((116, 44, 196, 82), (530, 44, 710, 84)),       # 9:41 | bars, Wi-Fi, battery (780-wide frame)
                 "android": ((50, 34, 128, 66), (664, 32, 734, 66))}[args.status_bar]   # 10:30 | Wi-Fi, battery
        k = w / 780.0
        sh = int(round(90 * k))
        gmask = np.zeros((sh, w), bool)
        for x0, y0, x1, y1 in boxes:
            gmask[int(y0 * k):int(round(y1 * k)), int(x0 * k):int(round(x1 * k))] = True

        def highpass(a: np.ndarray) -> np.ndarray:   # a - its 7x7 mean
            p = np.pad(a.astype(np.float32), 3, mode="edge")
            c = np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            return a - (c[7:, 7:] - c[:-7, 7:] - c[7:, :-7] + c[:-7, :-7]) / 49.0

        def glyph_share(f: int, S: dict, H: dict) -> float:
            core = gmask & (np.abs(H[f - 1]) >= 30) & (np.abs(H[f + 1]) >= 30) & (np.sign(H[f - 1]) == np.sign(H[f + 1]))
            core &= np.abs(S[f + 1] - S[f - 1]) <= 8
            if f - 2 in S:
                core &= np.abs(S[f - 1] - S[f - 2]) <= 8
            if f + 2 in S:
                core &= np.abs(S[f + 2] - S[f + 1]) <= 8
            nc = int(core.sum())
            if nc < 200:
                return 0.0
            return float((core & (np.abs(S[f] - S[f - 1]) >= 24) & (np.abs(S[f] - S[f + 1]) >= 24)).sum()) / nc

        S, H, shares, last = {}, {}, {}, -1
        for i, raw in enumerate(decode_stream(path, f"crop={w}:{sh}:0:0,format=gray", "gray", w, sh, 1)):
            S[i] = raw.reshape(sh, w).astype(np.int16)
            H[i] = highpass(S[i])
            if i >= 3:
                shares[i - 2] = glyph_share(i - 2, S, H)   # frames f-2..f+2 are in (frame 1: no f-2)
            for old in [j for j in S if j < i - 4]:
                del S[old], H[old]
            last = i
        if last >= 2:
            shares[last - 1] = glyph_share(last - 1, S, H)  # the last-but-one frame: no f+2
        bad_sb = [(f, v) for f, v in sorted(shares.items()) if v >= 0.35 and f not in allowed]
        worst_sb = max(shares.items(), key=lambda kv: kv[1]) if shares else (0, 0.0)
        check("status bar: no one-frame change of its glyphs", not bad_sb,
              f"{len(bad_sb)}" + ("" if not bad_sb else ": " + ", ".join(f"f{f} ({v:.2f})" for f, v in bad_sb[:20]))
              + f"; max share of glyph pixels off for one frame {worst_sb[1]:.2f} at f{worst_sb[0]} (fail >= 0.35)")

    # ---- contact sheet
    tw = 160
    th = int(round(crop[3] * tw / crop[2]))
    thumbs = list(decode_stream(path, crop_vf + f"select=not(mod(n\\,15)),scale={tw}:{th}:flags=area,format=rgb24",
                                "rgb24", tw, th, 3))
    cols = 8
    rows = max(1, (len(thumbs) + cols - 1) // cols)
    font = load_font(14)
    sheet = Image.new("RGB", (cols * tw, rows * th), (32, 32, 32))
    draw = ImageDraw.Draw(sheet)
    for k, raw in enumerate(thumbs):
        im = Image.fromarray(raw.reshape(th, tw, 3))
        x, y = (k % cols) * tw, (k // cols) * th
        sheet.paste(im, (x, y))
        label = f"{k * 15}"
        draw.rectangle((x, y, x + 8 + 8 * len(label), y + 18), fill=(0, 0, 0))
        draw.text((x + 4, y + 2), label, fill=(255, 255, 0), font=font)
    stem, _ = os.path.splitext(os.path.abspath(path))
    sheet_path = args.sheet or (stem + ".contact.png")
    sheet.save(sheet_path)
    print(f"  contact sheet: {sheet_path} ({len(thumbs)} frames, every 15th)")

    failed = [c for c in checks if not c[1]]
    if failed:
        print("FAILED:")
        for name, _, detail in failed:
            print(f"  - {name}: {detail}")
        return 1
    print("all checks passed")
    return 0


# --------------------------------------------------------------------------
# taps preview
# --------------------------------------------------------------------------

def cmd_taps(args) -> int:
    src = open_source(args.inp)
    geo = resolve_geometry(src, args.region, args.screen_width_pt)
    print(f"input {src.width}x{src.height}, {src.count} frames; geometry: {geo.describe()}")
    taps = load_taps(args.taps, args.screen_width_pt)
    overlay = Overlay(taps, RING, geo.px_per_pt, geo.window_y0_pt, geo.crop[2], geo.crop[3])
    i = args.frame
    frame = src.frame(geo.crop, args.start_frame + i)
    overlay.apply(i, frame)
    im = Image.fromarray(frame)
    draw = ImageDraw.Draw(im)
    font = load_font(max(14, int(round(6 * geo.px_per_pt))))
    for tap in taps:
        pts = [(tap.x_pt, tap.y_pt)] + ([tap.to_pt] if tap.to_pt else [])
        for j, (x_pt, y_pt) in enumerate(pts):
            x, y = x_pt * geo.px_per_pt, (y_pt - geo.window_y0_pt) * geo.px_per_pt
            col = (255, 0, 0) if j == 0 else (255, 128, 0)
            r = 6 * geo.px_per_pt
            draw.line((x - r, y, x + r, y), fill=col, width=2)
            draw.line((x, y - r, x, y + r), fill=col, width=2)
            draw.ellipse((x - r, y - r, x + r, y + r), outline=col, width=2)
            label = f"#{tap.index} {tap.kind} f{tap.frame}" + (" to" if j else "") + f" ({x_pt:g},{y_pt:g})pt"
            draw.text((x + r + 4, y - r), label, fill=col, font=font)
    draw.text((8, 8), f"frame {i} of the output ({i / FPS:.3f} s); window y0 {geo.window_y0_pt:g} pt",
              fill=(255, 0, 0), font=font)
    im.save(args.out)
    states = overlay.states.get(i, [])
    for cx, cy, ri, ro, a in states:
        print(f"  ring at frame {i}: centre ({cx:.1f}, {cy:.1f}) px, inner r {ri:.1f} px, outer r {ro:.1f} px, alpha {a:.3f}")
    if not states:
        print(f"  no ring is visible at frame {i}")
    print(f"wrote {args.out}")
    return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="finish_clip.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def geometry_args(sp):
        sp.add_argument("--region", default="top",
                        help="which 402x603 pt window to keep: top | bottom | <y0 in pt> (default top)")
        sp.add_argument("--screen-width-pt", type=float, default=DEFAULT_SCREEN_W_PT,
                        help=f"screen width in pt; px/pt = input width / this (default {DEFAULT_SCREEN_W_PT:g})")

    f = sub.add_parser("finish", help="crop, overlay taps, scale and encode a clip")
    f.add_argument("--in", dest="inp", required=True, help="constant-60 fps video, or a directory of numbered PNG/JPG frames")
    f.add_argument("--out", required=True, help="output .mp4")
    geometry_args(f)
    f.add_argument("--start-frame", type=int, default=0, help="first input frame to keep (default 0)")
    f.add_argument("--frames", type=int, default=None, help="number of frames to keep (default: all)")
    f.add_argument("--taps", default=None, help="taps.json with the tap indicators to composite")
    f.add_argument("--avatar-pop", default=None, help="optional JSON spec for floating circular 60fps avatar zoom-pop (animated_userpics)")
    f.add_argument("--island", default="none",
                   help="Dynamic Island: 'none' (default since 2026-11-13, the user's decision: the pill stays as on a real "
                        "device — the fill smeared non-flat backgrounds and erased the leftmost signal bar), 'auto' (detect a "
                        "black pill in the status-bar band of the first frame and fill it with the surrounding background on "
                        "every frame), or 'X,Y,W,H' in pt of the full screen")
    f.add_argument("--seam", choices=("check", "force", "none"), default="check",
                   help="check: fail if first/last differ; force: check, then make the last frame a bit-identical copy of the first")
    f.add_argument("--allow-seam", action="store_true", help="do not fail the seam check")
    f.add_argument("--dissolve-to-start", type=int, default=0, metavar="N",
                   help="cross-fade the last N output frames into frame 0 (the last frame = frame 0; effects' loop)")
    f.add_argument("--allow-fps", action="store_true", help="accept inputs whose frame rate is not tagged 60/1")
    f.add_argument("--crf", type=float, default=15, help="x264 CRF (default 15)")
    f.add_argument("--preset", default="slow", help="x264 preset (default slow)")
    f.add_argument("--colour-ref", default=None, help="read the colour tags from this clip instead of the built-in bt709 set")
    f.set_defaults(func=cmd_finish)

    v = sub.add_parser("verify", help="check a finished clip (or, with --region, a capture) and write a contact sheet")
    v.add_argument("--in", dest="inp", required=True)
    v.add_argument("--loop", action="store_true", help="require the last frame to be bit-identical to the first")
    v.add_argument("--region", default=None, help="treat the file as a capture and analyse only this window (top|bottom|<pt>)")
    v.add_argument("--status-bar", choices=("ios", "android"), default=None,
                   help="top-window clips: gate frame 0's status bar — ios: four cellular bars; android: no black corner "
                        "masks and no camera cutout (stage 2, DECISIONS.md items 2 and 9)")
    v.add_argument("--screen-width-pt", type=float, default=DEFAULT_SCREEN_W_PT)
    v.add_argument("--profile", action="store_true", help="print the per-frame motion profile")
    v.add_argument("--sheet", default=None, help="contact sheet path (default: next to the input, <name>.contact.png)")
    v.add_argument("--allow-glitch", type=int, action="append", default=None, metavar="F",
                   help="a frame the single-frame glitch tests let pass (a one-frame change looked at and found natural; repeatable)")
    v.add_argument("--taps", default=None,
                   help="the taps.json the clip was finished with: a touch-down frame that equals the frame before it because "
                        "only the composited ring had moved is listed, not failed as a hold")
    v.set_defaults(func=cmd_verify)

    c = sub.add_parser("compose", help="join takes with cube rotations into one window intermediate (message_privacy)")
    c.add_argument("--take", action="append", required=True, help="NAME=path of a 60 fps take (repeatable)")
    c.add_argument("--timeline", required=True, help="NAME:a-b,cube:FROM[@j]>TO[@k]:a-b:left|right,... (clip frames)")
    c.add_argument("--region", default="top")
    c.add_argument("--screen-width-pt", type=float, default=DEFAULT_SCREEN_W_PT)
    c.add_argument("--out", required=True)
    c.add_argument("--taps", action="append", help="NAME=taps.json of a take (repeatable)")
    c.add_argument("--taps-out")
    c.set_defaults(func=cmd_compose)

    e = sub.add_parser("scene", help="pm_noforwards' Screenshot Blocked scene over a take (a lossless window intermediate)")
    e.add_argument("--in", dest="inp", required=True)
    e.add_argument("--out", required=True)
    e.add_argument("--still", type=int, required=True, help="the take's frame the scene shows (the chat without messages)")
    e.add_argument("--status-frame", type=int, required=True, help="a frame with white status bar glyphs on a dark header")
    e.add_argument("--status-height", type=float, default=54.0, help="the status bar's height, pt")
    e.add_argument("--start", type=int, default=630, help="the flash's frame")
    e.add_argument("--zoom", type=int, default=749, help="the zoom back's first frame")
    e.add_argument("--end", type=int, default=768, help="the first live frame after the zoom")
    e.add_argument("--frames", type=int, default=None)
    e.add_argument("--label", default="Screenshot Blocked")
    e.add_argument("--label-y", type=float, default=176.0, help="the label's centre, px of the 780-wide clip")
    e.add_argument("--mock-scale", type=float, default=0.70)
    e.add_argument("--mock-top", type=float, default=262.0, help="the card's top, px of the 780-wide clip")
    e.add_argument("--region", default="top")
    e.add_argument("--screen-width-pt", type=float, default=DEFAULT_SCREEN_W_PT)
    e.set_defaults(func=cmd_scene)

    t = sub.add_parser("taps", help="preview a taps.json over one still frame")
    t.add_argument("--in", dest="inp", required=True)
    t.add_argument("--taps", required=True)
    t.add_argument("--frame", type=int, required=True, help="output frame index to render")
    t.add_argument("--out", required=True, help="preview image (.png)")
    t.add_argument("--start-frame", type=int, default=0, help="same trim as the finish run")
    geometry_args(t)
    t.set_defaults(func=cmd_taps)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
