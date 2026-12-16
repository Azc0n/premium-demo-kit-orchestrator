#!/usr/bin/env python3
"""raw_motion.py <take.raw.mp4> [threshold 0.5] [gap 0.12]: the motion segments of a simulator recording in its own
timestamps (whole screen, downscaled grey) — for setting normalize_take.py --frame0 by hand when its anchor search picks
a wrong event (stage 3, 2026-11-26: last_seen A, infinite_reactions)."""
import subprocess, sys
import numpy as np
r = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5; gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.12
ts = [float(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time", "-of", "csv=p=0", r], capture_output=True, text=True).stdout.split()]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", r, "-vf", "scale=100:217", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 217, 100).astype(int)
segs = []; cur = None
for i in range(1, min(len(ts), len(fr))):
    d = np.abs(fr[i] - fr[i - 1]).mean()
    if d > thr:
        if cur and ts[i] - cur[1] < gap:
            cur[1] = ts[i]; cur[2] = max(cur[2], d)
        else:
            if cur: segs.append(cur)
            cur = [ts[i], ts[i], d]
if cur: segs.append(cur)
for s in segs:
    print(f"{s[0]:.3f}-{s[1]:.3f} max {s[2]:.1f}")
