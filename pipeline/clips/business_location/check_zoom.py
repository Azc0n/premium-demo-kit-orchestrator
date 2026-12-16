#!/usr/bin/env python3
"""Measure the zoom transition of a business_location clip (stage 2, DECISIONS 26) against the old clip's curve.

    check_zoom.py <clip.mp4> [--script script.json] [--px-per-dp 1.9403] [--open 26,58] [--close 144,178]

Tracks the map pin (the only saturated red between 150 and 345 dp of the window) frame by frame: its tip's x gives
the progress p of the zoom (thumbnail centre -> the pin's place on the Location screen), its height the screen's
scale. Fits the start frame t0 of the model p(k) = bezier((k - t0) / duration) and prints, for the way in and the
way back: t0, the frame the transition completes, the rmse of the fit, and the per-frame table. Also prints the dim
of the profile (mean luma against frame 0 in a patch the card reaches last). Reads frames with ffmpeg (passthrough).

Expected on a good Android take (script.json of stage 2): open t0 30.0-32.0, close t0 149.0-151.0, rmse <= 0.02,
dim at half-way ~0.85, at the end ~0.70 (while the patch is still outside the card).
The old clip itself: check_zoom.py premium_promo_videos/android/business_location.mp4 --px-per-dp 2 --open 28,54 --close 148,173
-> open t0 30.0, close t0 150.0, rmse 0.004.
"""
import argparse
import json
import subprocess
import sys

import numpy as np


def frames(path):
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip().split(",")
    w, h = int(probe[0]), int(probe[1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw, np.uint8, n * w * h * 3).reshape(n, h, w, 3)


def bezier(x1, y1, x2, y2, t):
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(40):
        s = (lo + hi) / 2
        x = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
        lo, hi = (s, hi) if x < t else (lo, s)
    s = (lo + hi) / 2
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3


def pin(frame, k):
    """(tip x, tip y, height) in dp of the red pin between 150 and 345 dp, or None."""
    y0, y1 = int(150 * k), int(345 * k)
    f = frame[y0:y1].astype(np.int16)
    m = (f[..., 0] > 180) & (f[..., 1] < 120) & (f[..., 2] < 120)
    ys, xs = np.where(m)
    if len(ys) < 12:
        return None
    cy, cx = np.median(ys), np.median(xs)
    sel = (np.abs(ys - cy) < 60 * k) & (np.abs(xs - cx) < 40 * k)
    ys, xs = ys[sel], xs[sel]
    tip = xs[ys >= ys.max() - 1].mean()
    return tip / k, (ys.max() + y0) / k, (ys.max() - ys.min() + 1) / k


def measure(fr, k, a, b, x_thumb, x_screen, curve, duration, back):
    rows = []
    for n in range(a, min(b, len(fr) - 1) + 1):
        p = pin(fr[n], k)
        if p is None:
            rows.append((n, None, None))
            continue
        prog = (x_thumb - p[0]) / (x_thumb - x_screen)
        rows.append((n, 1 - prog if back else prog, p[2]))
    best = None
    for t0 in np.arange(a - 2, b, 0.1):
        err = [(bezier(*curve, (n - t0) / duration) - v) ** 2 for n, v, _ in rows if v is not None]
        if err and (best is None or np.mean(err) < best[0]):
            best = (float(np.mean(err)), float(t0))
    return rows, best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--script")
    ap.add_argument("--px-per-dp", type=float, default=780 / 402)
    ap.add_argument("--open", default="26,58")
    ap.add_argument("--close", default="144,178")
    args = ap.parse_args()
    curve, duration = (0.35, 0.05, 0.0, 1.0), 20.0
    if args.script:
        z = json.load(open(args.script, encoding="utf-8")).get("zoomTransition") or {}
        curve = tuple(z.get("curve", curve))
        duration = float(z.get("duration", duration / 60)) * 60
    fr = frames(args.video)
    k = args.px_per_dp
    oa, ob = (int(v) for v in args.open.split(","))
    ca, cb = (int(v) for v in args.close.split(","))
    thumb = pin(fr[0], k)
    screen = pin(fr[(ob + ca) // 2], k)
    if thumb is None or screen is None:
        sys.exit("no pin found on frame 0 (the thumbnail's marker) or on the map hold")
    print(f"{len(fr)} frames, {fr.shape[2]}x{fr.shape[1]}; thumbnail marker tip ({thumb[0]:.1f}, {thumb[1]:.1f}) dp h {thumb[2]:.1f}; "
          f"screen pin tip ({screen[0]:.1f}, {screen[1]:.1f}) dp h {screen[2]:.1f}; model {duration:.0f} frames bezier{curve}")
    ref = fr[0].astype(np.float32)
    py0, py1, px0, px1 = int(500 * k), int(570 * k), int(8 * k), int(40 * k)
    ok = True
    for name, a, b, back in (("open", oa, ob, False), ("close", ca, cb, True)):
        rows, best = measure(fr, k, a, b, thumb[0], screen[0], curve, duration, back)
        if best is None:
            print(f"{name}: no pin"); ok = False
            continue
        mse, t0 = best
        rmse = mse ** 0.5
        print(f"{name}: t0 = f{t0:.1f} (first visible step f{int(np.floor(t0 + 1e-6)) + 1}), complete f{t0 + duration:.1f}, rmse {rmse:.4f}")
        print("  frame  progress  model   pin h dp  dim (valid while the patch at 8-40 x 500-570 dp is outside the card)")
        for n, v, hgt in rows:
            dim = float(fr[n][py0:py1, px0:px1].astype(np.float32).mean() / max(ref[py0:py1, px0:px1].mean(), 1e-3))
            shown = bezier(*curve, (n - t0) / duration)
            print(f"  f{n:<5d} {'   -   ' if v is None else f'{v:7.3f}'}  {shown:6.3f}  {'  -  ' if hgt is None else f'{hgt:6.1f}'}   {dim:5.3f}")
        if rmse > 0.03:
            ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
