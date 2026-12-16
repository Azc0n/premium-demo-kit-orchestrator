#!/usr/bin/env python3
"""Per-frame screen colour of a take, for a mesh background that follows the recording (CONFIG.meshPalette).

    mesh_palette.py <clip dir>      # reads <clip dir>/config.js (offset, loop, fps) and take.mp4, writes mesh-palette.json

For every clip frame the average colour of the top part of the screen (above the QR card: the backdrop, the
pattern, the status bar) is taken from the take and smoothed with a short lag, so a colour change on screen
reaches the background a few frames later, over about a second (see TRANSITION). Output: [[r,g,b], …] per clip frame, 0-255.
"""
import json, os, re, subprocess, sys
clip = sys.argv[1]
FF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'node_modules', 'ffmpeg-static', 'ffmpeg')
cfg = open(os.path.join(clip, 'config.js')).read()
num = lambda k, d: float(re.search(r'\b%s:\s*([\d.]+)' % k, cfg).group(1)) if re.search(r'\b%s:\s*([\d.]+)' % k, cfg) else d
offset, loop, fps = num('offset', 0.0), num('loop', 20.0), int(num('fps', 60))
# the band between the status bar and the card: y 140..520 of 2622 at 1206 wide; averaged to one pixel
raw = subprocess.run([FF, '-loglevel', 'error', '-ss', str(offset), '-t', str(loop), '-i', os.path.join(clip, 'take.mp4'),
                      '-vf', f'fps={fps},crop=1206:380:0:140,scale=1:1:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
frames = [tuple(raw[i:i+3]) for i in range(0, len(raw) - 2, 3)]
want = round(loop * fps)
frames = (frames + [frames[-1]] * want)[:want]
# A colour change on screen is instant (one frame); the background takes it over ~1 s: a critically damped
# second-order filter (two cascaded first-order stages), which has no visible kink at the start and settles
# to ~95% within TRANSITION seconds, with no overshoot.
TRANSITION = 1.0
tau = TRANSITION * fps / 4.75          # two stages of this time constant reach 95% at ≈4.75·tau
out, mid, cur = [], list(frames[0]), list(frames[0])
for f in frames:
    mid = [m + (v - m) / tau for m, v in zip(mid, f)]
    cur = [c + (m - c) / tau for c, m in zip(cur, mid)]
    out.append([round(c) for c in cur])
json.dump(out, open(os.path.join(clip, 'mesh-palette.json'), 'w'))
print(f'{len(out)} frames, first {out[0]}, mid {out[len(out)//2]}, last {out[-1]} → mesh-palette.json')
