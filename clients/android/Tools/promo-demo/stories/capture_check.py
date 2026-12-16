#!/usr/bin/env python3
"""Is a screen capture really 60 fps? Two checks on the raw file, independent of the container's rate:

  1. presentation timestamps of every frame (`ffprobe -show_entries frame=pts_time`): distinct frames per
     second and the largest gap between frames while something moves;
  2. decoded-frame uniqueness: consecutive frames that are identical (within a noise threshold) are
     duplicates, i.e. the recorder repeated a frame instead of capturing a new one.

    capture_check.py <video> [--fps 60] [--max-gap-ms 20] [--min-fps 59] [--motion-threshold 1.0]

Exit status 1 when the capture does not meet the thresholds. Used by record.py.
"""
import argparse
import json
import subprocess
import sys

import numpy as np


def frame_pts(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time",
                          "-of", "json", path], check=True, capture_output=True, text=True).stdout
    return np.array([float(f["pts_time"]) for f in json.loads(out)["frames"] if "pts_time" in f])


def decoded_frames(path, w=320, h=714):
    """Downscaled grayscale frames in the file's own frame order (no fps conversion).

    -fps_mode passthrough matters: without it ffmpeg resamples a variable-rate capture (the emulator
    records ~46 fps with real timestamps) to the stream's nominal 60 fps by repeating frames, so frame
    indexes no longer match the timestamps from frame_pts() (measured: a 1.3x stretched timeline)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h},format=gray", "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w)


def blackframe_duplicates(path):
    """Frame numbers ffmpeg flags as identical to the previous frame (tblend difference + blackframe)."""
    import re
    out = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf", "tblend=all_mode=difference,blackframe=amount=99.5:threshold=3",
                          "-fps_mode", "passthrough", "-f", "null", "-"], capture_output=True, text=True).stderr
    return sorted(int(m) for m in re.findall(r"blackframe.*?frame:(\d+)", out))


def runs(mask):
    """(start, length) of every run of True in a boolean array."""
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            out.append((i, j - i))
            i = j
        else:
            i += 1
    return out


def analyze(path, max_gap_ms=20.0, min_fps=59.0, motion_threshold=1.0, noise_max=2, min_pause_frames=4, clear_motion=16):
    """A repeated frame is an interval whose two frames differ by no more than codec noise (max abs diff
    <= noise_max anywhere) in a run shorter than min_pause_frames that sits between moving intervals -
    the signature of a dropped/duplicated frame. Longer identical runs are genuine pauses of the UI
    (e.g. the loading shimmer is off-screen for part of its sweep) and are not stutter."""
    pts = frame_pts(path)
    frames = decoded_frames(path)
    n = min(len(pts), len(frames))
    pts, frames = pts[:n], frames[:n]
    mean_diff = np.empty(n - 1)
    max_diff = np.empty(n - 1, dtype=np.int32)
    for i in range(n - 1):
        d = np.abs(frames[i + 1].astype(np.int16) - frames[i].astype(np.int16))
        mean_diff[i] = d.mean()
        max_diff[i] = d.max()
    gaps = np.diff(pts) * 1000.0
    identical = max_diff <= noise_max
    moving = ~identical & (mean_diff > motion_threshold * 0.05)   # anything beyond noise counts as motion
    strong = mean_diff > motion_threshold

    clear = max_diff >= clear_motion                             # unmistakable motion (not sub-noise shimmer/pulse)

    def isolated(mask, strong):
        """Intervals of `mask` lying in short runs with (clear) motion on both sides."""
        ctx = clear if strong else moving
        out = np.zeros(len(mask), dtype=bool)
        for start, length in runs(mask):
            if length < min_pause_frames:
                before = ctx[max(0, start - 3):start].any() if start > 0 else False
                after = ctx[start + length:start + length + 3].any() if start + length < len(mask) else False
                if before and after:
                    out[start:start + length] = True
        return out

    dup = isolated(identical, True)
    ambiguous = isolated(identical, False) & ~dup   # identical frame amid changes of < clear_motion levels: could be either
    bf = np.zeros(len(max_diff), dtype=bool)
    for fr in blackframe_duplicates(path):
        if 0 <= fr - 1 < len(bf):
            bf[fr - 1] = True
    bf_isolated = isolated(bf, True)
    active = moving | dup                                        # intervals that should have shown motion
    result = {
        "frames": int(n),
        "duration_s": float(pts[-1] - pts[0]) if n > 1 else 0.0,
        "mean_fps": float((n - 1) / (pts[-1] - pts[0])) if n > 1 and pts[-1] > pts[0] else 0.0,
        "mean_gap_ms": float(gaps.mean()) if len(gaps) else 0.0,
        "max_gap_ms_during_motion": float(gaps[strong].max()) if strong.any() else 0.0,
        "gaps_over_limit_during_motion": int((gaps[strong] > max_gap_ms).sum()) if strong.any() else 0,
        "motion_intervals": int(moving.sum()),
        "pause_frames": int((identical & ~dup).sum()),
        "repeated_frames_during_motion": int(dup.sum()),
        "ambiguous_frames_subtle_motion": int(ambiguous.sum()),
        "ffmpeg_blackframe_dups_during_motion": int(bf_isolated.sum()),
        "unique_fps_during_motion": 0.0,
    }
    if active.any():
        motion_time = float(gaps[active].sum() / 1000.0)
        result["unique_fps_during_motion"] = float(moving.sum()) / motion_time if motion_time > 0 else 0.0
    result["ok"] = (result["max_gap_ms_during_motion"] <= max_gap_ms
                    and result["repeated_frames_during_motion"] == 0
                    and result["ffmpeg_blackframe_dups_during_motion"] == 0
                    and result["unique_fps_during_motion"] >= min_fps)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--max-gap-ms", type=float, default=20.0)
    ap.add_argument("--min-fps", type=float, default=59.0)
    ap.add_argument("--motion-threshold", type=float, default=1.0)
    args = ap.parse_args()
    r = analyze(args.video, args.max_gap_ms, args.min_fps, args.motion_threshold)
    for k, v in r.items():
        print(f"{k:34s} {v:.3f}" if isinstance(v, float) else f"{k:34s} {v}")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
