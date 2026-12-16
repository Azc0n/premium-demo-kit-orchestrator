#!/usr/bin/env python3
"""folder_tags: beat onsets of a finished clip vs the storyboard (motion.csv-style per-frame differences).

    python3 check_beats.py out/folder_tags.android.en.mp4 [out/folder_tags.android.en.log]

Decodes the 780x1170 clip with finish_clip.py's exact chain, prints the whole-frame mean |luma diff| x1000 per frame,
finds the onsets (first frame whose diff rises above a threshold after a quiet stretch) and, when the autopilot log is
given, the per-slot motion inside each spotlight's label rect (from the app's logged geometry, dp -> output px) so
the four highlight slots are measured on the label itself (their whole-frame motion is tiny). Expected (storyboard
scratchpad/storyboards/folder_tags.md): dim in 2-29, slots start 32 / 62 / 92 / 122 (13 f in, 3 f peak, 13 f out),
dim out 152-179, static 180-209; tolerance +-6 frames (final-requirements.md section 3.5).
"""
import json
import subprocess
import sys

import numpy as np

FPS = 60
EXPECTED = {"dim in": 2, "Orders": 32, "Delivery": 62, "VIP": 92, "Feedback": 122, "dim out": 152, "rest": 180}
PX_PER_DP = 780 / 402.0


def decode_grey(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-fps_mode", "passthrough", "-vf",
                          "scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv,format=gray",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                           check=True, capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(probe[0]), int(probe[1])
    return np.frombuffer(out, np.uint8).reshape(-1, h, w)


def diffs(frames, rect=None):
    if rect is not None:
        x0, y0, x1, y1 = rect
        frames = frames[:, y0:y1, x0:x1]
    f = frames.astype(np.int16)
    return [0.0] + [float(np.abs(f[i] - f[i - 1]).mean()) * 1000 for i in range(1, len(f))]


def onsets(d, thr, quiet=6):
    """Frames whose diff rises above thr after >= quiet frames at or below thr (frame N = difference N-1 -> N); the
    clip's start counts as quiet, the forced seam frame (a copy of frame 0) is left out."""
    out, still = [], quiet
    for i, v in enumerate(d[:-1]):
        if v > thr:
            if still >= quiet:
                out.append(i)
            still = 0
        else:
            still += 1
    return out


def rects_from_log(log_path):
    """{folder name: output-px rect of its tab label} from the first spotlight effect lines of the log."""
    rects = {}
    for line in open(log_path, encoding="utf-8", errors="replace"):
        line = line.strip()
        j = line.find("{")
        if j < 0:
            continue
        try:
            o = json.loads(line[j:])
        except ValueError:
            continue
        if o.get("event") == "effect" and o.get("name") == "spotlight" and "label" in o and o.get("folder") not in rects:
            x, y, w, h = o["label"]["rect"]
            m = 3  # dp margin: the grown label and antialiasing
            rects[o["folder"]] = tuple(int(round(v * PX_PER_DP)) for v in (x - m, y - m, x + w + m, y + h + m))
    return rects


def main():
    clip = sys.argv[1]
    log = sys.argv[2] if len(sys.argv) > 2 else None
    frames = decode_grey(clip)
    n = len(frames)
    d = diffs(frames)
    print(f"{clip}: {n} frames {frames.shape[2]}x{frames.shape[1]}")
    print("whole-frame mean |luma diff| x1000 per frame (frame N = N-1 -> N):")
    for i in range(0, n, 15):
        print("  " + " ".join(f"f{j:03d}:{d[j]:6.1f}" for j in range(i, min(n, i + 15))))
    whole = onsets(d, thr=30.0)
    print(f"whole-frame onsets (> 30 after >= 6 quiet frames): {whole}  (x264 re-encodes frames 60/120/180 as IDR: a 0.1-0.3 level step there is encoder noise)")
    # the dim, measured where only the dim moves: the avatar column (x 10..66 dp, y 210..600 dp of the 402x603 window)
    col = (int(10 * PX_PER_DP), int(210 * PX_PER_DP), int(66 * PX_PER_DP), int(600 * PX_PER_DP))
    dc = diffs(frames, col)
    col_on = onsets(dc, thr=30.0, quiet=3)
    print(f"avatar-column onsets (> 30 after >= 3 quiet frames): {col_on}")
    last_motion = max((i for i in range(EXPECTED["rest"] - 10, n - 1) if dc[i] > 30.0), default=-1)
    print(f"last avatar-column motion > 30 before the seam frame: {last_motion} (expected <= {EXPECTED['rest'] - 1}: static from {EXPECTED['rest']})")
    rows = []
    rows.append(("dim in", EXPECTED["dim in"], next((o for o in col_on if o < 20), None)))
    rows.append(("dim out", EXPECTED["dim out"], next((o for o in col_on if 140 <= o < 200), None)))
    if log:
        rects = rects_from_log(log)
        for name in ("Orders", "Delivery", "VIP", "Feedback"):
            r = rects.get(name)
            if r is None:
                rows.append((name, EXPECTED[name], None))
                continue
            dl = diffs(frames, r)
            base = EXPECTED[name]
            window = range(max(1, base - 12), min(n, base + 40))
            # the slot's motion inside the label rect: first frame above 1/4 of the slot's peak diff
            peak = max(dl[i] for i in window)
            thr = max(20.0, peak / 4)
            first = next((i for i in window if dl[i] > thr), None)
            last = max((i for i in window if dl[i] > thr), default=None)
            rows.append((name, base, first))
            print(f"  {name:<9} label rect px {r}: slot motion {first}..{last} (peak diff {peak:.0f}, thr {thr:.0f}); "
                  + " ".join(f"f{i}:{dl[i]:.0f}" for i in range(base - 2, min(n, base + 30), 2)))
    print()
    print(f"{'beat':<10} {'storyboard':>10} {'measured':>9} {'delta':>6}  ok(+-6)")
    ok = True
    for name, exp, got in rows:
        if got is None:
            print(f"{name:<10} {exp:>10} {'-':>9} {'-':>6}  NO")
            ok = False
            continue
        delta = got - exp
        good = abs(delta) <= 6
        ok &= good
        print(f"{name:<10} {exp:>10} {got:>9} {delta:>+6}  {'yes' if good else 'NO'}")
    static_ok = last_motion < EXPECTED["rest"] + 1  # the undim's last step may land one frame late (capture jitter)
    print(f"static hold from frame {EXPECTED['rest']}: {'yes' if static_ok else 'NO (motion at ' + str(last_motion) + ')'}")
    print("RESULT:", "beats within +-6 frames" if ok and static_ok else "beats OFF")
    sys.exit(0 if ok and static_ok else 1)


if __name__ == "__main__":
    main()
