#!/usr/bin/env python3
"""Beat-onset check of a business_hours take against the storyboard (pipeline/storyboards/business_hours.md).

    python3 check_beats.py out/business_hours.android.en.mp4 out/business_hours.android.en.log

Decodes the delivered clip (the exact ffmpeg chain of finish_clip.py) and measures the per-frame change in the band
below the hours row's tap ring (the location row's bottom, the tab strip and the posts grid: y >= 700 px of 1170, i.e.
>= 361 dp; the ring is centred on the chevron at ~264 dp and reaches 343 dp at its largest), where only the schedule's
expand/collapse moves the picture. Reported per storyboard beat: the first changed frame, the peak and the last changed
frame; the expand touch is f30 (first change f31), the collapse touch f149 (first change f150), the expanded hold is
static by f60 and the collapsed hold from f180; the last 30 frames must equal frame 0. x264 re-encodes frames 60, 120,
180 and the seam copy 209 as IDR (-g 60): they show steps of up to ~1/255 against their neighbours in the delivered
file (none in the lossless intermediate), so the thresholds sit above that noise. The autopilot log's actual beat times
are printed beside the schedule, and the t0 / end geometry lines compared. Exit code 1 when an onset is more than 6
frames off, something still moves in the loop hold, or the end state differs from the start.

Stage 2 (DECISIONS 5): the press ripple is back. It covers the whole hours cell (the expanded one reaches into the
band) and fades for ~45 frames after each tap in steps of 0-4 grey levels, long after the rows have stopped. A step
therefore counts as motion only when it also changes some 8x8 block of the band by PEAK or more levels (a row moving by
one pixel changes its text blocks by tens; the ripple's fade and the IDR steps stay under 5) - the same rule as the
hold tests of finish_clip.py verify and takes.py.
"""
import json
import re
import subprocess
import sys

import numpy as np

FPS = 60
W, H = 780, 1170
TOL = 6
BAND_Y0 = 700          # px: below the ring's reach
MOTION = 1.0           # mean abs grey (0..255) over the band; the IDR steps stay below it
HOLD = 1.0
PEAK = 6.0             # grey levels in the strongest 8x8 block: below it a step is a faint fade (ripple) or an IDR step


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-fps_mode", "passthrough",
                          "-vf", "scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv,format=gray",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def script_lines(text):
    out = []
    for line in text.splitlines():
        m = re.search(r"(\{.*\})\s*$", line.strip())
        if m:
            try:
                out.append(json.loads(m.group(1)))
            except ValueError:
                pass
    return out


def first_peak_last(diffs, lo, hi, thr):
    """diffs[i] = frame i -> i+1 (the change is visible in frame i+1); returns frame numbers."""
    idx = [i for i in range(lo, min(hi, len(diffs))) if diffs[i] > thr]
    if not idx:
        return None, None, None
    peak = max(idx, key=lambda i: diffs[i])
    return idx[0] + 1, peak + 1, idx[-1] + 1


def main():
    clip, log = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
    g = decode(clip)
    n = len(g)
    body = g[:, BAND_Y0:, :]
    bh, bw = body.shape[1] // 8, body.shape[2] // 8
    means, peaks = [], []
    for i in range(n - 1):
        ad = np.abs(body[i + 1] - body[i])
        means.append(float(ad.mean()))
        peaks.append(float(ad[:bh * 8, :bw * 8].reshape(bh, 8, bw, 8).mean(axis=(1, 3)).max()))
    # a step is motion when the band changes on average AND somewhere strongly; a faint fade keeps its mean for the report only
    diffs = [m if pk >= PEAK else 0.0 for m, pk in zip(means, peaks)]
    faint = [(i + 1, round(means[i], 2), round(peaks[i], 1)) for i in range(n - 1) if means[i] > MOTION and peaks[i] < PEAK]
    print(f"{clip}: {n} frames; band y >= {BAND_Y0} px, motion threshold {MOTION}/255 with a block peak >= {PEAK:g} levels")
    if faint:
        print(f"  faint steps (mean above the threshold, no 8x8 block changes by {PEAK:g}+ levels: ripple fade / IDR), not motion: "
              + ", ".join(f"f{f} ({m}, peak {pk})" for f, m, pk in faint[:40]))
    bad = []
    for name, lo, hi, want_first, want_peak, want_static in (("expand", 25, 110, 31, 36, 60), ("collapse", 140, 179, 150, 160, 180)):
        first, peak, last = first_peak_last(diffs, lo, hi, MOTION)
        print(f"  {name:9s} first changed frame {first} (storyboard {want_first}, delta {first - want_first if first else None:+}), peak {peak} (storyboard ~{want_peak}), "
              f"last changed {last} (storyboard static from {want_static})")
        if first is None or abs(first - want_first) > TOL:
            bad.append(f"{name} onset {first} vs {want_first}")
        if last is not None and last > want_static + TOL:
            bad.append(f"{name} still moving at {last} (static expected from {want_static})")
    hold = [(i + 1, round(diffs[i], 2)) for i in range(179, n - 1) if diffs[i] > HOLD]
    steps = [(i + 1, round(means[i], 2)) for i in range(179, n - 1) if 0.05 < means[i] and diffs[i] <= HOLD]
    print(f"  loop hold 180-{n - 1}: frames with motion {hold or 'none'}; encoder / faint steps: {steps or 'none'}")
    if hold:
        bad.append(f"motion in the loop hold: {hold}")
    seam = float(np.abs(g[-1] - g[0]).mean())
    print(f"  seam: last vs first frame mean abs grey {seam:.4f} ({'bit-identical' if seam == 0 else 'NOT identical'})")
    if seam > 0.0001:
        bad.append(f"seam {seam:.4f}")
    if log:
        lines = script_lines(open(log, encoding="utf-8").read())
        # the .log holds autopilot.log followed by the logcat copy of the same lines: keep the first occurrence of each
        seen, unique = set(), []
        for l in lines:
            key = json.dumps(l, sort_keys=True)
            if key not in seen:
                seen.add(key)
                unique.append(l)
        lines = unique
        print("  autopilot beats (recorded take):")
        for l in lines:
            if "beat" in l and not l.get("warmup") and "actual" in l and l["action"] in ("tap", "longPress", "drag"):
                d = (l["actual"] - l["scheduled"]) * FPS
                print(f"    beat {l['beat']} {l['action']:<8} scheduled {l['scheduled']:.3f} actual {l['actual']:.3f} ({d:+.2f} fr) {l.get('target') or ''} at ({l.get('x')}, {l.get('y')}) dp")
        geo = {l.get("tag"): l for l in lines if l.get("event") == "geometry" and not l.get("warmup")}
        t0, end = geo.get("t0"), geo.get("end")
        if t0 and end:
            r0 = [(r["pos"], r["top"], r["height"]) for r in t0["lists"][0].get("rows", [])] if t0.get("lists") else []
            r1 = [(r["pos"], r["top"], r["height"]) for r in end["lists"][0].get("rows", [])] if end.get("lists") else []
            p0, p1 = t0.get("profile", {}), end.get("profile", {})
            same = r0 == r1 and p0.get("arrow") == p1.get("arrow") and p0.get("hoursExpanded") == p1.get("hoursExpanded") is False
            print(f"  geometry t0 vs end: rows {'equal' if r0 == r1 else 'DIFFER'} ({len(r0)} / {len(r1)}), arrow {p0.get('arrow')} / {p1.get('arrow')}, "
                  f"hoursExpanded {p0.get('hoursExpanded')} / {p1.get('hoursExpanded')}, extraHeight {p0.get('extraHeight')} / {p1.get('extraHeight')}")
            for r in r0:
                print(f"    row {r[0]}: top {r[1]} px ({r[1] / 3:.1f} dp), height {r[2]} px ({r[2] / 3:.1f} dp)")
            if not same:
                bad.append("geometry t0 != end")
    if bad:
        print("FAIL:", "; ".join(bad))
        sys.exit(1)
    print("OK: every onset within ±6 frames, nothing moves in the loop hold, the end state equals the start")


if __name__ == "__main__":
    main()
