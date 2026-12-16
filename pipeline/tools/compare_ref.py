#!/usr/bin/env python3
"""compare_ref.py <feature> <ios|android> --new <video> [--prev <video>] [--out png] [--cols 10]

Stage 3 (2026-11-26, «сравнивать новые ролики со старыми эталонами … чтобы не было регрессии в качестве и
артистичности»): puts the supplied original reference (premium_promo_videos/<platform>/<feature>.mp4), the previous delivery
and the new clip side by side at the same seconds, draws the three motion curves (mean grey change per frame, on the
reference's clock) under the frames, and prints each one's duration and its motion events (onsets of bursts), so beat
timing, holds on the key moment and missing effects show at a glance."""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = "@PROJECT@"


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=width,height,nb_read_frames,duration", "-of", "json", path], capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    n = int(s.get("nb_read_frames") or 0)
    return int(s["width"]), int(s["height"]), n, float(s.get("duration") or n / 60.0)


def motion(path, w=96):
    W, H, n, d = probe(path)
    h = int(round(w * H / W / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h},fps=60", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16)
    m = np.zeros(len(fr))
    m[1:] = np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2))
    return m, len(fr) / 60.0


def events(m, thr=None):
    thr = thr if thr is not None else max(0.6, np.percentile(m, 75))
    ev, on = [], False
    for i, v in enumerate(m):
        if v > thr and not on:
            ev.append(i / 60.0); on = True
        elif v < thr * 0.5:
            on = False
    return ev


def frame_at(path, t, height):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", f"scale=-2:{height}",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    from io import BytesIO
    try:
        return Image.open(BytesIO(raw)).convert("RGB")
    except Exception:
        return Image.new("RGB", (int(height * 2 / 3), height), (40, 0, 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("feature"); ap.add_argument("platform")
    ap.add_argument("--new", required=True); ap.add_argument("--prev"); ap.add_argument("--ref")
    ap.add_argument("--out"); ap.add_argument("--cols", type=int, default=10); ap.add_argument("--height", type=int, default=210)
    a = ap.parse_args()
    ref = a.ref or os.path.join(ROOT, "premium_promo_videos", a.platform, a.feature + ".mp4")
    rows = [("REF", ref)] + ([("PREV", a.prev)] if a.prev else []) + [("NEW", a.new)]
    curves = {}
    for lab, p in rows:
        m, d = motion(p)
        curves[lab] = (m, d)
        ev = events(m)
        print(f"{lab:4s} {d:6.2f} s  events at " + " ".join(f"{e:.2f}" for e in ev[:24]))
    dref = curves["REF"][1]; dnew = curves["NEW"][1]
    T = min(dref, dnew)
    ts = [T * (i + 0.5) / a.cols for i in range(a.cols)]
    tiles = []
    for lab, p in rows:
        tiles.append([frame_at(p, t, a.height) for t in ts])
    tw = max(im.width for r in tiles for im in r); th = a.height
    pw = tw * a.cols + 60; ph = th * len(rows) + 150
    img = Image.new("RGB", (pw, ph), (18, 18, 18)); dr = ImageDraw.Draw(img)
    for r, (lab, _) in enumerate(rows):
        dr.text((6, r * th + th // 2), lab, fill=(255, 255, 255))
        for c, im in enumerate(tiles[r]):
            img.paste(im, (60 + c * tw + (tw - im.width) // 2, r * th))
    for c, t in enumerate(ts):
        dr.text((60 + c * tw + 4, len(rows) * th + 2), f"{t:.2f}s", fill=(200, 200, 200))
    # motion curves on the reference's clock (x = seconds over max duration)
    y0 = len(rows) * th + 18; H = 120; D = max(c[1] for c in curves.values())
    colors = {"REF": (255, 200, 60), "PREV": (120, 120, 255), "NEW": (80, 230, 120)}
    top = max(np.percentile(c[0], 99) for c in curves.values()) or 1.0
    for lab, (m, d) in curves.items():
        pts = [(60 + (i / 60.0) / D * (pw - 70), y0 + H - min(1.0, v / top) * H) for i, v in enumerate(m)]
        dr.line(pts, fill=colors.get(lab, (255, 255, 255)), width=1)
        dr.text((pw - 60, y0 + 12 * list(curves).index(lab)), lab, fill=colors.get(lab))
    out = a.out or os.path.join(ROOT, "pipeline/logs/s3/compare", f"{a.feature}.{a.platform}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
