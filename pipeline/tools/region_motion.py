#!/usr/bin/env python3
"""Where a region of a raw take moves: region_motion.py take.raw.mp4 x,y,w,h(px) [threshold=12] — prints the runs of
motion (max grey step >= threshold) in the rectangle with their capture times, and the frame count."""
import subprocess, sys
import numpy as np
raw = sys.argv[1]
x, y, w, h = [int(v) for v in sys.argv[2].split(",")]
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0
ts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time", "-of", "csv=p=0", raw],
                    capture_output=True, text=True).stdout.split()
ts = [float(t.strip(",")) for t in ts if t.strip(",")]
out = subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-fps_mode", "passthrough", "-vf", f"crop={w}:{h}:{x}:{y},format=gray", "-f", "rawvideo", "-"],
                     capture_output=True).stdout
f = np.frombuffer(out, np.uint8).reshape(-1, h, w).astype(np.int16)
d = [0.0] + [float(np.abs(f[i] - f[i - 1]).max()) for i in range(1, len(f))]
runs, cur = [], None
for i in range(len(f)):
    if d[i] >= thr:
        if cur is None:
            cur = [ts[i], ts[i], 1]
        else:
            cur[1] = ts[i]; cur[2] += 1
    elif cur is not None and ts[i] - cur[1] > 0.25:
        runs.append(cur); cur = None
if cur:
    runs.append(cur)
print(f"{len(f)} frames over {ts[-1]:.2f} s; moving frames {sum(1 for v in d if v >= thr)}")
for a, b, n in runs:
    print(f"  motion {a:.3f} .. {b:.3f} s ({b - a:.3f} s, {n} frames, {n / max(b - a, 1e-6):.1f} fps)")
