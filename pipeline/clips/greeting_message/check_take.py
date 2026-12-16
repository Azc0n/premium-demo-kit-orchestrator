#!/usr/bin/env python3
"""greeting_message iOS, stage 2 (DECISIONS 32): where is the dino's phase on a take? Read-only; prints numbers.

    check_take.py <clip.mp4>            # the 780x1170 delivery, or the 1206x2622 take.mp4 (the top 603 pt are used)

It decodes the greeting sticker's rectangle (121, 290, 160x160 pt, the autopilot's `sticker=` geometry) of every frame
through ffmpeg and prints:
  * the peek: the frame where the dino's head is highest (target 89 = the TGS's frame 89 = the old clip's f89),
    and the first frame without the dino's green after it (target 97-100: it has sunk; the card fades f94-f104);
  * the "Hi" balloon (its blue rim and letters): its size on f0 (target: full, as on the old clip's f0), the first
    frame where it is below half (target 24) and the first frame of the tail where it is above half again (262-265);
  * the seam on the sticker's rectangle: f269 against f0, f268 against f0 and f269 against f1 (mean |d| of the grey
    levels). Run this on take.mp4 (the delivery's f269 is a forced copy of f0). Target: f269~f0 is the smallest of
    the three and at most ~0.6 of f1~f0 (stage 1's accepted take: 0.94 against 1.82-2.16; one sticker step is ~2).
    When f268~f0 (or f269~f1) is the small one the tail restart is one sticker frame ahead (tail `frame` 146); when
    none of the three is small it is behind (tail `frame` 148). The finisher's own seam check looks at the whole
    window (threshold 0.5/255) and cannot see a one-frame sticker mismatch (~0.25/255 there).
Needs ffmpeg on PATH (or FFMPEG) and numpy.
"""
import os
import subprocess
import sys

import numpy as np

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
RECT_PT = (111.0, 280.0, 180.0, 180.0)   # the sticker's 160 pt square with a 10 pt margin
SCREEN_W_PT = 402.0


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    width = int(subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", path],
                               capture_output=True, text=True, check=True).stdout.strip().strip(","))
    scale = width / SCREEN_W_PT
    x, y, w, h = [int(round(v * scale)) for v in RECT_PT]
    w -= w % 2
    h -= h % 2
    proc = subprocess.Popen([FFMPEG, "-v", "error", "-i", path, "-vf", "crop=%d:%d:%d:%d" % (w, h, x, y), "-fps_mode", "passthrough",
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    frames = []
    size = w * h * 3
    while True:
        data = proc.stdout.read(size)
        if len(data) < size:
            break
        frames.append(np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3).astype(np.int16))
    proc.wait()
    count = len(frames)
    print("%s: %d frames, %.4f px/pt, sticker rect %dx%d px at (%d, %d)" % (os.path.basename(path), count, scale, w, h, x, y))

    tops, limes, balloons = [], [], []
    for a in frames:
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        lime = (g > 200) & (r > 90) & (r < 200) & (b < 70)            # the dino's body
        rows = np.where(lime.sum(axis=1) > 2)[0]
        tops.append(float(rows.min()) / scale if len(rows) else -1.0)
        limes.append(float(lime.sum()) / scale ** 2)
        # the balloon: its blue rim and blue "Hi" in the rectangle's left 45 %, between 15 % and 60 % of its height
        # (the pool's blue is lower; the chat's bubbles, which cross this rectangle later, have no blue)
        zone = a[int(h * 0.15):int(h * 0.60), :int(w * 0.45)]
        zr, zg, zb = zone[..., 0], zone[..., 1], zone[..., 2]
        blue = (zb > 190) & (zr < 110) & (zg > 70) & (zg < 215)
        balloons.append(float(blue.sum()) / scale ** 2)

    def grey(a):
        return (a[..., 0] * 299 + a[..., 1] * 587 + a[..., 2] * 114) / 1000.0

    head = min(120, count)
    visible = [i for i in range(head) if tops[i] >= 0]
    if visible:
        peak = min(visible, key=lambda i: tops[i])
        gone = next((i for i in range(peak, head) if limes[i] < 4.0), None)
        print("peek: the head is highest on f%d (target 89); tops f%d..f%d: %s" % (
            peak, max(0, peak - 6), min(head - 1, peak + 8), " ".join("%.0f" % tops[i] for i in range(max(0, peak - 6), min(head, peak + 9)))))
        print("sink: no dino green from f%s (target 97-100)" % ("?" if gone is None else gone))
    full = max(balloons) if balloons else 0.0
    half = next((i for i in range(0, head) if balloons[i] < 0.5 * full), None)
    tail_first = next((i for i in range(max(0, count - 40), count) if balloons[i] > 0.5 * full), None)
    print("balloon (pt2 of its blue; ~22 is the zone's floor, the burst after it reaches ~120): f0 %.0f, the clip's largest %.0f "
          "(target: f0 >= 0.7 of the largest); below half of the largest from f%s (target 24, +-1); above half again in the tail "
          "from f%s (target 262-265)" % (balloons[0] if balloons else 0.0, full, "?" if half is None else half, "?" if tail_first is None else tail_first))
    print("balloon f0..f36: %s" % " ".join("%.0f" % v for v in balloons[:37]))
    print("balloon f%d..f%d: %s" % (max(0, count - 30), count - 1, " ".join("%.0f" % v for v in balloons[max(0, count - 30):])))
    if count >= 270:
        def diff(i, j):
            return float(np.abs(grey(frames[i]) - grey(frames[j])).mean())
        print("seam on the sticker rect (mean |d| grey): f269~f0 %.2f, f268~f0 %.2f, f269~f1 %.2f, f1~f0 %.2f (one sticker step, for scale)" % (
            diff(269, 0), diff(268, 0), diff(269, 1), diff(1, 0)))


if __name__ == "__main__":
    main()
