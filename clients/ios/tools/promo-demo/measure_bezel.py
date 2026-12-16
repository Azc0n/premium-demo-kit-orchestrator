#!/usr/bin/env python3
"""Measure the transparent screen hole of a device bezel PNG (for devices.js).

usage: measure_bezel.py <bezel.png>
Prints the canvas size, the phone's bounding box, the screen hole and an estimate of the corner
radius. The hole is scanned through the middle row and through a column at 30% of the phone's
width, so a centred camera cutout does not distort the result.
"""
import os, subprocess, sys

FF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'node_modules', 'ffmpeg-static', 'ffmpeg')
path = sys.argv[1]
probe = subprocess.run([FF, '-i', path], capture_output=True, text=True).stderr
import re
m = re.search(r', (\d+)x(\d+)', probe)
W, H = int(m.group(1)), int(m.group(2))
d = subprocess.run([FF, '-loglevel', 'error', '-i', path, '-vf', 'alphaextract', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
a = lambda x, y: d[y * W + x]
cy = H // 2
xs = [x for x in range(W) if a(x, cy) > 0]
bx0, bx1 = min(xs), max(xs)
cx = bx0 + (bx1 - bx0) * 3 // 10
ys = [y for y in range(H) if a(cx, y) > 0]
by0, by1 = min(ys), max(ys)
x0 = W // 2
while x0 > 0 and a(x0 - 1, cy) == 0: x0 -= 1
x1 = W // 2
while x1 < W - 1 and a(x1 + 1, cy) == 0: x1 += 1
y0 = cy
while y0 > 0 and a(cx, y0 - 1) == 0: y0 -= 1
y1 = cy
while y1 < H - 1 and a(cx, y1 + 1) == 0: y1 += 1
# corner radius: walk the diagonal from the hole's bounding corner inward. Outside the device outline the
# PNG is transparent, then comes the opaque frame, then the screen hole again; the distance at which the
# hole is entered is r·(1 − 1/√2) for a corner radius r.
step = 0
while step < 600 and a(x0 + step, y0 + step) == 0: step += 1      # transparent corner outside the device
while step < 600 and a(x0 + step, y0 + step) > 0: step += 1      # the frame
radius = round(step / (1 - 2 ** -0.5))
print(f'canvas: [{W}, {H}]')
print(f'phone bbox: x {bx0}..{bx1} ({bx1 - bx0 + 1}px), y {by0}..{by1} ({by1 - by0 + 1}px)')
print(f'hole: [{x0}, {y0}, {x1 - x0 + 1}, {y1 - y0 + 1}]')
print(f'radius: ~{radius}')
