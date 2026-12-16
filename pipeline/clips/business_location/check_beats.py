#!/usr/bin/env python3
"""Beat-onset check of a business_location take against the storyboard (pipeline/storyboards/business_location.md).

    python3 check_beats.py out/business_location.android.en.mp4 out/business_location.android.en.log

Decodes the delivered clip (the exact ffmpeg chain of finish_clip.py) and measures the per-frame change in a region
no tap ring reaches (x < 560 px of 780, y >= 320 px of 1170: the ring on the map thumbnail, centred near (722, 613) px,
reaches x 569 at its largest; the ring on the back pill, near (54, 155) px, reaches y 308), where only the app's own
open / close transition moves the picture. Reported per storyboard beat: the first changed frame, the peak and the last
changed frame; the open touch is f30 (first change f31, the storyboard's OPEN 31-50), the close touch f149 (first
change f150-151, the storyboard's CLOSE 151-169), the map hold is static by f51 and the profile hold from f170 (the
check uses f180, the last 30 frames must equal frame 0). x264 re-encodes frames 60, 120, 180 and the seam copy 209 as
IDR (-g 60): they show steps of up to ~1/255 against their neighbours in the delivered file (none in the lossless
intermediate), so the thresholds sit above that noise. The autopilot log's actual beat times are printed beside the
schedule, and the t0 / end geometry lines compared (rows and the thumbnail point). Exit code 1 when an onset is more
than 6 frames off, something still moves in the loop hold, or the end state differs from the start.
"""
import json
import re
import subprocess
import sys

import numpy as np

FPS = 60
W, H = 780, 1170
TOL = 6
X1, Y0 = 560, 320      # px: the region no ring reaches
MOTION = 1.0           # mean abs grey (0..255) over the region; the IDR steps stay below it
HOLD = 1.0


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
    body = g[:, Y0:, :X1]
    diffs = [float(np.abs(body[i + 1] - body[i]).mean()) for i in range(n - 1)]
    print(f"{clip}: {n} frames; region x < {X1} px, y >= {Y0} px, motion threshold {MOTION}/255")
    bad = []
    for name, lo, hi, want_first, want_peak, want_static in (("open", 25, 110, 31, 40, 51), ("close", 140, 179, 151, 160, 170)):
        first, peak, last = first_peak_last(diffs, lo, hi, MOTION)
        print(f"  {name:6s} first changed frame {first} (storyboard {want_first}, delta {first - want_first if first else None:+}), peak {peak} (storyboard ~{want_peak}), "
              f"last changed {last} (storyboard static from {want_static})")
        if first is None or abs(first - want_first) > TOL:
            bad.append(f"{name} onset {first} vs {want_first}")
        if last is not None and last > want_static + TOL:
            bad.append(f"{name} still moving at {last} (static expected from {want_static})")
    hold = [(i + 1, round(diffs[i], 2)) for i in range(179, n - 1) if diffs[i] > HOLD]
    steps = [(i + 1, round(diffs[i], 2)) for i in range(179, n - 1) if 0.05 < diffs[i] <= HOLD]
    print(f"  loop hold 180-{n - 1}: frames with motion {hold or 'none'}; encoder steps below {HOLD}: {steps or 'none'}")
    if hold:
        bad.append(f"motion in the loop hold: {hold}")
    maphold = [(i + 1, round(diffs[i], 2)) for i in range(50, 148) if diffs[i] > HOLD]
    print(f"  map hold 51-148: frames with motion {maphold or 'none'}")
    if maphold:
        bad.append(f"motion in the map hold: {maphold}")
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
        t0, end, mp = geo.get("t0"), geo.get("end"), geo.get("map")
        if t0 and end:
            r0 = [(r["pos"], r["top"], r["height"]) for r in t0["lists"][0].get("rows", [])] if t0.get("lists") else []
            r1 = [(r["pos"], r["top"], r["height"]) for r in end["lists"][0].get("rows", [])] if end.get("lists") else []
            p0, p1 = t0.get("profile", {}), end.get("profile", {})
            same = r0 == r1 and p0.get("thumb") == p1.get("thumb") and p0.get("extraHeight") == p1.get("extraHeight")
            print(f"  geometry t0 vs end: rows {'equal' if r0 == r1 else 'DIFFER'} ({len(r0)} / {len(r1)}), thumb {p0.get('thumb')} / {p1.get('thumb')}, "
                  f"extraHeight {p0.get('extraHeight')} / {p1.get('extraHeight')}, screen {t0.get('screen')} / {end.get('screen')}")
            for r in r0:
                print(f"    row {r[0]}: top {r[1]} px ({r[1] / 3:.1f} dp), height {r[2]} px ({r[2] / 3:.1f} dp)")
            if not same or t0.get("screen") != end.get("screen"):
                bad.append("geometry t0 != end")
        if mp and mp.get("lists"):
            rows = mp["lists"][0].get("rows", [])
            print(f"  Location screen ({mp.get('screen')}) rows at t=1.5:")
            for r in rows:
                print(f"    row {r['pos']} {r['class']}: top {r['top']} px ({r['top'] / 3:.1f} dp), height {r['height']} px ({r['height'] / 3:.1f} dp)")
    if bad:
        print("FAIL:", "; ".join(bad))
        sys.exit(1)
    print("OK: every onset within ±6 frames, nothing moves in the holds, the end state equals the start")


if __name__ == "__main__":
    main()
