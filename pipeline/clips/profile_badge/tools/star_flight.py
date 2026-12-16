#!/usr/bin/env python3
"""star_flight.py — the 3D star's flight of the old profile_badge clip (DECISIONS 33), as data and as rendered frames.

The old iOS clip's star was tracked frame by frame (pipeline/stage2/profile_badge/ios/frames/tools/track_star.py on the
old 1170x1754 frames, 3 px/pt): centre and bbox height in points of a 390-pt screen. This script smooths those tracks,
adds the spin (a full turn about the vertical axis; fit_spin.py) and the colour (blue in the list, the Premium gradient
in the air, the chat's purple accent in the header), writes `star_flight.json` for the apps and renders every frame of
both flights with the app's own Premium star model (assets/star/star2.scn = PremiumUI/Resources/star2, decompressed)
through tools/render_star_flight.swift (macOS SceneKit, offscreen).

    python3 tools/star_flight.py            # json + frames into assets/star/{push,pop}/
    python3 tools/star_flight.py --json     # json only

In the apps a frame n is drawn as a square of side h(n) / STAR_FILL centred on centre(n), where centre(n) maps the old
track's offset from its start badge onto the new screen's two badges (x and y scaled separately) and h(n) is the old
height scaled by the new badges' sizes at the ends (402/390 in between).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
STAR = HERE / 'assets' / 'star'
STAR_SCALE = 0.140         # generous margin so tilted 3D star points + radiant bloom + sparkles NEVER clip frame borders
PX_PER_PT = 2.0            # frames are rendered for a 2x display (the star is moving; 3x adds bytes, not detail)

# old clip, push (list row -> chat header), frames f149..f192: centroid x, y (pt) and bbox height (pt)
PUSH = dict(
    f0=149,
    x=[198.1, 198.8, 200.1, 203.4, 207.4, 209.2, 212.8, 215.9, 216.9, 219.0, 221.0, 220.3, 223.9, 227.3, 229.3, 233.2,
       237.2, 240.9, 243.5, 245.8, 248.1, 250.0, 246.5, 246.2, 250.1, 252.4, 251.9, 248.2, 248.2, 248.0, 250.4, 247.0,
       249.0, 250.5, 251.6, 252.0, 253.2, 253.9, 254.2, 254.5, 254.1, 253.8, 253.1, 254.0],
    y=[363.6, 361.2, 354.6, 335.0, 311.9, 299.9, 276.9, 255.3, 245.1, 226.4, 209.6, 201.0, 186.9, 174.4, 168.4, 157.1,
       147.3, 142.8, 134.7, 127.0, 124.6, 116.9, 112.1, 107.5, 101.9, 100.8, 99.5, 93.8, 89.2, 87.3, 86.9, 86.8, 82.8,
       79.8, 78.3, 76.5, 75.5, 75.5, 74.4, 73.5, 72.8, 72.4, 72.0, 72.0],
    h=[13, 15, 20, 36, 55, 65, 83, 101, 111, 126, 142, 147, 147, 141, 137, 127, 115, 110, 100, 90, 85, 76, 69, 65, 58,
       53, 50, 46, 43, 40, 36, 33, 30, 28, 26, 24, 22, 20, 18, 16, 15, 14, 13.5, 13],
)
# old clip, pop (chat header -> list row), frames f30..f95
POP = dict(
    f0=30,
    x=[254.0, 241.3, 234.6, 231.8, 239.1, 241.1, 237.4, 228.9, 221.7, 217.1, 215.0, 218.9, 229.3, 229.7, 217.2, 220.9,
       226.2, 216.9, 213.4, 209.8, 206.4, 202.5, 200.1, 199.2, 198.8, 198.3, 197.8, 196.9, 196.3, 195.1, 195.8, 195.3,
       195.8, 196.6, 197.2, 197.5, 198.1, 198.3, 198.5, 198.5, 198.6, 198.6, 198.6, 198.7, 198.6, 198.5, 198.7, 198.7,
       198.5, 198.6, 198.5, 198.6, 198.4, 198.4, 198.5, 198.4, 198.5, 198.3, 198.4, 198.4, 198.3, 198.3, 198.2, 198.1,
       198.1, 198.1],
    y=[72.0, 79.5, 100.3, 111.7, 150.4, 169.3, 189.9, 204.1, 224.4, 235.8, 245.3, 267.7, 277.7, 285.0, 289.1, 293.6,
       309.0, 315.1, 315.2, 321.4, 325.0, 326.9, 330.7, 334.4, 334.7, 336.0, 337.7, 338.7, 341.4, 342.9, 345.0, 347.1,
       349.4, 351.0, 352.9, 354.1, 355.3, 356.0, 356.8, 357.5, 357.8, 358.3, 359.1, 359.3, 359.6, 360.2, 360.2, 360.6,
       361.1, 361.2, 361.6, 361.8, 361.8, 362.0, 362.1, 362.1, 362.4, 362.6, 362.7, 362.6, 362.8, 362.9, 363.0, 363.0,
       363.0, 363.1],
    h=[13, 14, 20, 30, 62, 94, 110, 124, 138, 146, 151, 159, 162, 174, 186, 192, 200, 196, 192, 177, 162, 154, 138,
       125, 118, 106, 95, 91, 82, 73, 66, 61, 55, 51, 47, 43, 40, 39, 36, 34, 32, 32, 30, 29, 27, 26, 24, 23, 23, 22,
       21, 20, 19, 19, 18, 18, 17, 17, 16.5, 16, 15.5, 15, 14.5, 14, 13.5, 13],
)


def bezier(x1, y1, x2, y2, xs):
    xs = np.clip(np.asarray(xs, float), 0, 1)
    lo, hi = np.zeros_like(xs), np.ones_like(xs)
    for _ in range(50):
        t = (lo + hi) / 2
        x = 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3
        lo, hi = np.where(x < xs, t, lo), np.where(x < xs, hi, t)
    t = (lo + hi) / 2
    return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3


def smooth(values, passes=2):
    v = np.asarray(values, float)
    for _ in range(passes):
        w = v.copy()
        w[1:-1] = 0.25 * v[:-2] + 0.5 * v[1:-1] + 0.25 * v[2:]
        v = w
    return v


def ramp(n, a, b):
    """0 before frame a, 1 after frame b, smoothstep between."""
    t = np.clip((np.asarray(n, float) - a) / max(1e-6, b - a), 0, 1)
    return t * t * (3 - 2 * t)


def settle_tail(track, from_n, to_n):
    """The old pop's last 20 frames shrink by fractions of a point per frame (sub-pixel steps: equal frames, read as
    holds): from frame `from_n` the track goes straight to its end values at `to_n` and stops there."""
    out = dict(track)
    for key in ('x', 'y', 'h'):
        v = list(track[key][:to_n + 1])
        a, b = v[from_n], track[key][-1]
        for i in range(from_n, to_n + 1):
            v[i] = a + (b - a) * (i - from_n) / float(to_n - from_n)
        out[key] = v
    return out


def flight(track, kind):
    if kind == 'pop':
        track = settle_tail(track, 44, 58)
    x, y, h = smooth(track['x']), smooth(track['y'], 1), smooth(track['h'], 1)
    n = np.arange(len(x))
    # the ends exact: the first and the last sample are the badges at rest
    x[0], y[0], h[0] = track['x'][0], track['y'][0], track['h'][0]
    x[-1], y[-1], h[-1] = track['x'][-1], track['y'][-1], track['h'][-1]
    if kind == 'push':
        spin = bezier(0.25, 0.0, 0.85, 0.8, n / 42.0)
        blue = 1 - ramp(n, 4, 13)          # blue while it leaves the row (old f154-f163 turn violet)
        purple = ramp(n, 29, 39)           # the chat's accent while it lands in the header
        u = n / max(1.0, len(n) - 1.0)
        pitch = 16.0 * np.sin(np.pi * u)   # subtle 3D forward tilt during flight (catches top-light bevels)
        roll = -14.0 * np.sin(np.pi * u)
        shine = u
    else:
        spin = bezier(0.70, 1.0, 0.70, 1.0, n / 37.0)
        purple = 1 - ramp(n, 3, 12)        # leaves the header in its accent colour
        blue = ramp(n, 36, 50)             # blue by the time it settles in the row (old f80)
        u = n / max(1.0, len(n) - 1.0)
        pitch = 14.0 * np.sin(np.pi * u)
        roll = 16.0 * np.sin(np.pi * u)
        shine = 1.0 - u
    frames = []
    for i in n:
        frames.append(dict(n=int(i), x=round(float(x[i]), 2), y=round(float(y[i]), 2), h=round(float(h[i]), 2),
                           yaw=round(float(-360.0 * spin[i]), 2), pitch=round(float(pitch[i]), 2),
                           roll=round(float(roll[i]), 2), shine=round(float(shine[i]), 3),
                           blue=round(float(blue[i]), 3), purple=round(float(purple[i]), 3),
                           file=f'{kind}/{int(i):03d}.png'))
    return dict(oldFirstFrame=track['f0'], screenWidth=390.0, start=dict(x=track['x'][0], y=track['y'][0], h=track['h'][0]),
                end=dict(x=track['x'][-1], y=track['y'][-1], h=track['h'][-1]), frames=frames)


def main():
    data = dict(
        _comment='profile_badge (DECISIONS 33): the old clip\'s 3D star flight, tracked on the old iOS clip (pt of a 390-pt '
                 'screen); written by tools/star_flight.py. A frame is a square image of side h / starFill (pt) centred on '
                 'the mapped centre; spin and colour are in the pictures.',
        starFill=None,
        pxPerPt=PX_PER_PT,
        push=flight(PUSH, 'push'),
        pop=flight(POP, 'pop'),
    )
    # the face-on star's height as a fraction of the frame: measured on a render (alpha bbox)
    STAR.joinpath('push').mkdir(parents=True, exist_ok=True)
    STAR.joinpath('pop').mkdir(parents=True, exist_ok=True)
    renderer = HERE / 'tools' / 'render_star_flight.swift'
    probe = STAR / 'probe'
    probe.mkdir(exist_ok=True)
    spec = json.dumps(dict(scale=STAR_SCALE, frames=[dict(file='face.png', side=400, yaw=0, blue=0, purple=0)]))
    (probe / 'spec.json').write_text(spec)
    subprocess.run(['swift', '-module-cache-path', '/tmp/swift-cache', str(renderer), str(STAR / 'star2.scn'), str(STAR / 'texture.jpg'), str(probe), str(probe / 'spec.json')], check=True)
    from PIL import Image
    a = np.asarray(Image.open(probe / 'face.png').convert('RGBA'))[..., 3]
    ys, xs = np.nonzero(a > 16)
    fill = (ys.max() - ys.min() + 1) / a.shape[0]
    cy = ((ys.max() + ys.min()) / 2 + 0.5) / a.shape[0]
    cx = ((xs.max() + xs.min()) / 2 + 0.5) / a.shape[1]
    data['starFill'] = round(float(fill), 4)
    data['starCenter'] = [round(float(cx), 4), round(float(cy), 4)]
    print(f'face-on star: {fill:.3f} of the frame height, bbox centre at ({cx:.3f}, {cy:.3f}) of the frame')
    (HERE / 'star_flight.json').write_text(json.dumps(data, indent=1))
    if '--json' in sys.argv:
        return
    for kind in ('push', 'pop'):
        frames = []
        for f in data[kind]['frames']:
            side = int(np.ceil(f['h'] / fill * PX_PER_PT * (402.0 / 390.0) / 4.0) * 4)
            frames.append(dict(file=f['file'], side=max(16, side), yaw=f['yaw'], pitch=f['pitch'],
                               roll=f['roll'], shine=f['shine'], blue=f['blue'], purple=f['purple']))
        (STAR / f'{kind}_spec.json').write_text(json.dumps(dict(scale=STAR_SCALE, frames=frames)))
        subprocess.run(['swift', '-module-cache-path', '/tmp/swift-cache', str(renderer), str(STAR / 'star2.scn'), str(STAR / 'texture.jpg'), str(STAR), str(STAR / f'{kind}_spec.json')], check=True)
        # V3 optical polish: add radiant violet-cyan bloom aura & delicate orbiting 4-point diamond sparkles mid-flight
        total_n = len(frames)
        for idx, f in enumerate(frames):
            u = idx / max(1.0, total_n - 1.0)
            flight_env = float(np.sin(np.pi * u) ** 1.4)
            if flight_env < 0.04 or f['side'] < 40:
                continue
            p = STAR / f['file']
            im = Image.open(p).convert('RGBA')
            S = im.width
            star_np = np.asarray(im, dtype=np.float32) / 255.0
            yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
            c = (S - 1) * 0.5
            rad = S * 0.48
            nx = (xx - c) / rad
            ny = (yy - c) / rad
            r = np.sqrt(nx * nx + ny * ny)
            # Soft radial violet-magenta-cyan optical bloom behind the star
            bloom_a = np.exp(-r * r * 3.8) * (0.34 * flight_env) * np.clip((1.0 - r) * 3.0, 0.0, 1.0)
            bloom_col = np.zeros((S, S, 3), dtype=np.float32)
            bloom_col[..., 0] = 0.54 + 0.36 * np.clip(nx + 0.5, 0.0, 1.0)
            bloom_col[..., 1] = 0.38 + 0.28 * np.clip(0.5 - nx, 0.0, 1.0)
            bloom_col[..., 2] = 1.0
            # Composite star OVER bloom (straight alpha)
            sa = star_np[..., 3:4]
            ba = bloom_a[..., None]
            out_a = sa + ba * (1.0 - sa)
            safe_a = np.maximum(out_a, 1e-6)
            out_rgb = (star_np[..., :3] * sa + bloom_col * ba * (1.0 - sa)) / safe_a

            # 4 delicate twinkling 4-point diamond sparkle glints orbiting cleanly inside safe radius
            for sp_i, (ang0, r_orb, spd, sp_sz, phase) in enumerate((
                (0.5, 0.68, 2.2, 0.13, 0.0),
                (2.4, 0.72, -1.8, 0.11, 1.7),
                (4.3, 0.65, 2.6, 0.10, 3.1),
                (5.6, 0.74, -2.1, 0.09, 4.5),
            )):
                twinkle = (0.5 + 0.5 * np.sin(u * 14.0 + phase)) * flight_env
                if twinkle < 0.08:
                    continue
                ang = ang0 + u * spd * np.pi
                sx = c + np.cos(ang) * rad * r_orb
                sy = c + np.sin(ang) * rad * r_orb
                dx = (xx - sx) / (rad * sp_sz)
                dy = (yy - sy) / (rad * sp_sz)
                # 4-point crisp star glint kernel
                spark = (np.exp(-((dx * dx * 18.0) + (dy * dy * 1.4))) +
                         np.exp(-((dy * dy * 18.0) + (dx * dx * 1.4))) +
                         0.55 * np.exp(-((dx * dx + dy * dy) * 7.5)))
                spark = np.clip(spark * 0.85 * twinkle, 0.0, 0.92)[..., None]
                sp_col = np.array([0.96, 0.94, 1.0], dtype=np.float32)[None, None, :] if sp_i % 2 == 0 else np.array([0.78, 0.92, 1.0], dtype=np.float32)[None, None, :]
                new_a = spark + out_a * (1.0 - spark)
                new_rgb = (sp_col * spark + out_rgb * out_a * (1.0 - spark)) / np.maximum(new_a, 1e-6)
                out_a, out_rgb = new_a, new_rgb

            res = np.concatenate([np.clip(out_rgb * 255.0 + 0.5, 0, 255), np.clip(out_a * 255.0 + 0.5, 0, 255)], axis=-1).astype(np.uint8)
            Image.fromarray(res, mode='RGBA').save(p)
    print('frames:', sum(1 for _ in STAR.glob('push/*.png')), 'push,', sum(1 for _ in STAR.glob('pop/*.png')), 'pop')


if __name__ == '__main__':
    main()
