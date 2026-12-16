#!/usr/bin/env python3
"""seam_diff.py <video> [--a N] [--b M] [--grid 30] [--png out.png]
Where two frames of a clip differ (default: frame 0 vs the last frame, or --b): the mean grey difference, the cells of a
grid (pt-sized at 780 px = 402 pt when --grid is in pt) with the largest difference, and optionally a PNG with the two
frames and the difference map side by side. Stage 3 (2026-11-25): which region breaks a seam."""
import argparse, json, subprocess, sys
import numpy as np


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=width,height,nb_read_frames", "-of", "json", path], capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    return int(s["width"]), int(s["height"]), int(s.get("nb_read_frames") or s.get("nb_frames"))


def frame(path, n, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{n})", "-vsync", "0", "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.int16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--a", type=int, default=0)
    ap.add_argument("--b", type=int, default=None)
    ap.add_argument("--grid", type=float, default=30.0, help="cell size in pt (402 pt across)")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--png")
    a = ap.parse_args()
    w, h, n = probe(a.video)
    b = a.b if a.b is not None else n - 1
    fa, fb = frame(a.video, a.a, w, h), frame(a.video, b, w, h)
    ga, gb = fa.mean(axis=2), fb.mean(axis=2)
    d = np.abs(ga - gb)
    print(f"{a.video}: f{a.a} vs f{b}: mean {d.mean():.3f}/255, {int((d > 8).sum())} px > 8")
    ppt = w / 402.0
    cell = max(4, int(round(a.grid * ppt)))
    rows = []
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            c = d[y:y + cell, x:x + cell]
            rows.append((c.mean(), int((c > 8).sum()), x, y))
    rows.sort(reverse=True)
    for m, k, x, y in rows[:a.top]:
        print(f"  cell pt ({x / ppt:5.0f},{y / ppt:5.0f})-({(x + cell) / ppt:5.0f},{(y + cell) / ppt:5.0f}): mean {m:6.2f}, {k} px > 8")
    if a.png:
        from PIL import Image
        dm = np.clip(d * 4, 0, 255).astype(np.uint8)
        img = np.concatenate([fa.astype(np.uint8), fb.astype(np.uint8), np.stack([dm] * 3, axis=2)], axis=1)
        Image.fromarray(img).resize((img.shape[1] // 2, img.shape[0] // 2)).save(a.png)
        print("wrote", a.png)


if __name__ == "__main__":
    main()
