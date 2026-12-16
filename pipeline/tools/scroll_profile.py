#!/usr/bin/env python3
"""scroll_profile.py <video> [first last] [x0 x1]: per-frame vertical shift of the content (px, best match of a central
column strip within ±80 px) — fling freezes show as 0 inside a run of large shifts (verify misses them while other
things move). Stage 3 (2026-11-26)."""
import subprocess, sys
import numpy as np
v = sys.argv[1]; a = int(sys.argv[2]) if len(sys.argv) > 2 else 0; b = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
x0 = int(sys.argv[4]) if len(sys.argv) > 4 else 200; x1 = int(sys.argv[5]) if len(sys.argv) > 5 else 580
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", f"crop={x1-x0}:ih:{x0}:0", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
h = 1170; w = x1 - x0
fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16)
out = []
for i in range(max(1, a), min(len(fr), b + 1)):
    p, c = fr[i - 1][200:1000], fr[i]
    best = (1e9, 0)
    for s in range(-80, 81, 2):
        d = np.abs(p - c[200 - s:1000 - s]).mean()
        if d < best[0]:
            best = (d, s)
    out.append((i, best[1], best[0]))
print(" ".join(f"{i}:{s}" for i, s, _ in out))
