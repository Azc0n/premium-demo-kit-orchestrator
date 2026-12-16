#!/usr/bin/env python3
"""Local one-frame holds: frames where a group of 8x8 blocks moves on both neighbouring steps but stands still on this
one, while something else in the frame keeps moving (finish_clip.py verify misses those: its hold test looks at the
whole frame, so a sticker animating elsewhere masks a stalled slide or effect).
    local_holds.py <video> [--first N] [--last N] [--min-blocks 12] [--scale 3]
Prints one line per local hold: frame, held blocks (and their share of the blocks moving on both sides: a scroll over a
repetitive texture matches a few by chance), their bounding box in the video's pixels. Turning points of a
motion (a waving hand at its extreme) also show up: look at the frames before treating a line as a defect."""
import argparse, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--first", type=int, default=0)
ap.add_argument("--last", type=int, default=10 ** 9)
ap.add_argument("--min-blocks", type=int, default=12)
ap.add_argument("--scale", type=int, default=3)
ap.add_argument("--min-share", type=float, default=0.5)
a = ap.parse_args()
probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", a.video],
                       capture_output=True, text=True, check=True).stdout.strip().split(",")
W0, H0 = int(probe[0]), int(probe[1])
W, H = W0 // a.scale // 8 * 8, H0 // a.scale // 8 * 8
out = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"],
                     capture_output=True, check=True).stdout
F = np.frombuffer(out, np.uint8).reshape(-1, H, W).astype(np.int16)
n = len(F)
S = np.abs(np.diff(F, axis=0)).reshape(n - 1, H // 8, 8, W // 8, 8).mean(axis=(2, 4))  # S[i] = step i -> i+1
found = 0
for f in range(max(1, a.first), min(n - 3, a.last) + 1):
    before, here, after = S[f - 1], S[f], S[f + 1]   # steps into f, f -> f+1, f+1 -> f+2
    # f+1 repeats f in these blocks: the step into f and out of f+1 move, the step f -> f+1 does not
    both = (before >= 6) & (after >= 6)
    held = both & (here < 1.5)
    k = int(held.sum())
    share = k / max(1, int(both.sum()))
    # a share of the blocks moving on both sides: a scroll over a repetitive texture matches a few blocks by chance
    if k >= a.min_blocks and share >= a.min_share:
        ys, xs = np.where(held)
        sx = W0 / W
        print(f"f{f + 1}: {k} blocks ({share:.0%} of those moving on both sides) hold one frame (still f{f}->f{f + 1}), "
              f"box x {int(xs.min() * 8 * sx)}-{int((xs.max() + 1) * 8 * sx)} y {int(ys.min() * 8 * sx)}-{int((ys.max() + 1) * 8 * sx)} px")
        found += 1
print(f"local one-frame holds: {found}")
