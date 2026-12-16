#!/usr/bin/env python3
"""faster_download stand-ins (no source render supplied): an accretion-disk video and the PDF's black-hole thumbnail.

    pipeline/.venv/bin/python3 render_blackhole.py      # writes accretion-disk-loop.mp4 (6 s), accretion-disk.mp4 (3:14),
                                                         # accretion-disk-thumb.jpg, blackhole-thumb.jpg
A black hole's shadow, a tilted accretion disk (hot inner edge, orange-red outside, streaks turning with the gas, the
approaching side brighter) and its lensed far side as a ring around the shadow, over a faint star field. The motion is
periodic over the 6 s loop, so the 194 s file (the old clip's "3:14", decision D7) is that loop repeated.
"""
import os
import subprocess

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, LOOP_S = 640, 480, 60, 6.0
N = int(FPS * LOOP_S)


def frame(t, xs, ys, stars):
    cx, cy = 0.0, 0.04
    x, y = xs - cx, ys - cy
    r = np.hypot(x, y)
    tilt = 0.22                      # the disk's minor/major axis ratio
    u, v = x, y / tilt
    rho = np.hypot(u, v)
    th = np.arctan2(v, u)
    r_shadow, r_in, r_out = 0.17, 0.21, 0.62
    omega = 2 * np.pi / LOOP_S       # one turn of the pattern per loop (periodic)
    # the gas: streaks turning faster inside (two speeds, both whole turns per loop)
    swirl = (0.55 + 0.25 * np.sin(9 * th - 2 * omega * t + 7 * rho)
             + 0.2 * np.sin(23 * th - 4 * omega * t - 13 * rho))
    radial = np.clip((rho - r_in) / (r_out - r_in), 0, 1)
    inside = (rho > r_in) & (rho < r_out)
    heat = (1 - radial) ** 1.6
    doppler = 1.0 + 0.55 * np.cos(th)        # the approaching side brighter
    disk = np.where(inside, heat * swirl * doppler, 0.0)
    disk *= np.clip((r_out - rho) / 0.08, 0, 1)
    front = v > 0                             # the near half passes in front of the shadow
    hidden = (~front) & (r < r_shadow * 1.02)
    disk = np.where(hidden, 0.0, disk)
    # the lensed far side: a thin bright ring hugging the shadow, brightest above
    ring_r = r_shadow * 1.22
    ring = np.exp(-((r - ring_r) / 0.018) ** 2) * (0.75 + 0.35 * np.sin(np.arctan2(y, x) * -1 + omega * t)) * (0.6 + 0.4 * (y < 0))
    photon = np.exp(-((r - r_shadow * 1.04) / 0.006) ** 2) * 0.9
    lum = disk + ring + photon
    shadow = r < r_shadow
    lum = np.where(shadow & ~(front & inside), 0.0, lum)
    # colour: white-yellow when hot, orange-red when cooler
    hot = np.clip(lum, 0, 1.6)
    rch = np.clip(hot * 1.15, 0, 1)
    gch = np.clip(hot * 0.78 - 0.05, 0, 1) * (0.55 + 0.45 * (1 - radial))
    bch = np.clip(hot * 0.45 - 0.25, 0, 1) * (1 - radial)
    rgb = np.stack([rch, gch, bch], axis=-1)
    rgb = np.maximum(rgb, stars)
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    glow = img.filter(ImageFilter.GaussianBlur(12))
    out = np.clip(np.asarray(img, dtype=np.float32) + 0.9 * np.asarray(glow, dtype=np.float32), 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def main():
    aspect = W / H
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    xs = (xs / W - 0.5) * 2 * aspect * 0.5
    ys = (ys / H - 0.5) * 2 * 0.5
    rng = np.random.default_rng(7)
    stars = np.zeros((H, W, 3), np.float32)
    idx = rng.integers(0, H * W, 900)
    stars.reshape(-1, 3)[idx] = rng.uniform(0.15, 0.6, (900, 1))
    loop = os.path.join(HERE, "accretion-disk-loop.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p",
                            "-g", str(N), "-movflags", "+faststart", loop], stdin=subprocess.PIPE)
    first = None
    for i in range(N):
        im = frame(i / FPS, xs, ys, stars)
        if first is None:
            first = im
        enc.stdin.write(im.tobytes())
    enc.stdin.close()
    enc.wait()
    first.save(os.path.join(HERE, "accretion-disk-thumb.jpg"), quality=88)
    side = H
    sq = first.crop(((W - side) // 2, 0, (W + side) // 2, side)).resize((480, 480), Image.LANCZOS)
    sq.save(os.path.join(HERE, "blackhole-thumb.jpg"), quality=88)
    full = os.path.join(HERE, "accretion-disk.mp4")
    loops = int(194 / LOOP_S) + 1
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-stream_loop", str(loops), "-i", loop, "-t", "194", "-c", "copy",
                           "-movflags", "+faststart", full])
    print("wrote", loop, full, os.path.getsize(full) // 1024, "KB")


if __name__ == "__main__":
    main()
