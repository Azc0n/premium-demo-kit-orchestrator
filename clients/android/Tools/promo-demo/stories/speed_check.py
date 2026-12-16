#!/usr/bin/env python3
"""Do the story videos play at natural speed in the delivered clip?

The viewer draws a progress line at the top of every story that follows the player's position
(0 → story duration over the full line width). Its fill is measured on every frame of each story's
window (between the scheduled switches) and fitted against clip time: the slope divided by
width/duration is the playback speed (1.000 = natural). Whole-frame correlation against the source
video was tried first and is NOT reliable (the static background dominates and gave 0.93x/1.2x
for videos that play at 1.00x).

    speed_check.py clips/stories-after.mp4 [--profile profile.json] [--scenario after]
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

FPS = 60
WIDTH = 1280
MARGIN = 18              # the progress line runs from x≈16 to x≈1264 on this screen; skip its rounded caps
TOP, ROWS = 200, 120     # rows searched for the line (it sits at y≈260 while the story is settled)


def rows(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"crop={WIDTH}:{ROWS}:0:{TOP},format=gray",
                          "-fps_mode", "passthrough", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, ROWS, WIDTH).astype(np.int16)


def fill_px(frame, y):
    """Length of the filled (white) part of the line on row y, or -1 when there is no line."""
    band = frame[max(0, y - 1):y + 2].max(axis=0)
    if band[MARGIN + 4:MARGIN + 30].min() < 235:
        return -1
    filled = band[MARGIN:WIDTH - MARGIN] >= 235
    if not filled[0]:
        return -1
    # the fill is contiguous from the left edge
    end = np.argmin(filled) if not filled.all() else len(filled)
    return int(end)


def theil_sen(t, w):
    slopes = [(w[j] - w[i]) / (t[j] - t[i]) for i in range(len(t)) for j in range(i + 1, len(t)) if t[j] - t[i] >= 0.25]
    slope = float(np.median(slopes))
    b = float(np.median(w - slope * t))
    return slope, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--profile", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json"))
    ap.add_argument("--scenario", default="after")
    ap.add_argument("--tolerance", type=float, default=0.03)
    args = ap.parse_args()
    profile = json.load(open(args.profile))
    steps = profile["autopilot"]["scenarios"][args.scenario]
    hold = profile["autopilot"].get("launchHoldMs", 0) / 1000.0
    advances = [s["at"] / 1000.0 + hold for s in steps if s.get("type") == "command" and s.get("cmd") == "advance"]
    later = [s["at"] / 1000.0 + hold for s in steps[1:] if s.get("type") in ("swipe", "command") and s.get("cmd") != "advance"]
    bounds = [1.0] + advances + later[:1]       # story k is on screen from bounds[k] to bounds[k+1]
    stories = {}
    for c in profile.get("contacts", []):
        name = " ".join(x for x in (c.get("firstName"), c.get("lastName")) if x)
        if c.get("stories"):
            stories[name] = c["stories"][0]
    order = [n for n in profile.get("storyOrder", list(stories.keys())) if n in stories]
    frames = rows(args.clip)
    line_px = WIDTH - 2 * MARGIN
    ok = True
    for k in range(min(len(order), len(bounds) - 1)):
        story = stories[order[k]]
        duration = float(story["duration"])
        a, b = int((bounds[k] + 0.5) * FPS), int((bounds[k + 1] - 0.1) * FPS)
        if b > len(frames):
            break
        # the line's row: the one that is white at the left edge on most frames of the window
        y = max(range(ROWS), key=lambda yy: sum(fill_px(frames[f], yy) >= 0 for f in range(a, b, 10)))
        t, w = [], []
        for f in range(a, b, 2):
            px = fill_px(frames[f], y)
            if 20 < px < line_px - 20:
                t.append(f / FPS)
                w.append(px)
        t, w = np.array(t), np.array(w, dtype=float)
        if len(t) < 10:
            print(f"{order[k]} ({story['path']}): progress line not found ({len(t)} usable frames)")
            ok = False
            continue
        slope, b0 = theil_sen(t, w)
        rate = slope / (line_px / duration)
        resid = np.abs(w - (slope * t + b0))
        flag = "" if abs(rate - 1.0) <= args.tolerance else "  <-- NOT NATURAL SPEED"
        ok &= not flag
        print(f"{order[k]} ({story['path']}, {duration:g} s): progress line at y={TOP + y}, {slope:.1f} px/s over clip "
              f"{t.min():.2f}-{t.max():.2f}s -> playback {rate:.3f}x (1.0 = natural; {len(t)} frames, median residual "
              f"{np.median(resid) / (line_px / duration) * 1000:.0f} ms); playback started at {-b0 / slope:.2f}s{flag}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
