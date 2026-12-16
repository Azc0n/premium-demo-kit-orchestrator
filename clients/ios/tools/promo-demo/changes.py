#!/usr/bin/env python3
"""List moments where the recorded screen starts changing (to align tap overlays).

usage: changes.py <video.mp4> [threshold]
Extracts a tiny grayscale version of the recording with ffmpeg and prints the
timestamps (seconds) where the mean absolute frame difference rises above the
threshold after a quiet period.
"""
import os, subprocess, sys, tempfile

FF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'node_modules', 'ffmpeg-static', 'ffmpeg')
video = sys.argv[1]
threshold = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
W, H, FPS = 60, 130, 60
raw = subprocess.run([FF, '-loglevel', 'error', '-i', video, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
n = len(raw) // (W * H)
prev = None
quiet = 0
events = []
for i in range(n):
    frame = raw[i * W * H:(i + 1) * W * H]
    if prev is not None:
        diff = sum(abs(a - b) for a, b in zip(frame, prev)) / (W * H)
        if diff > threshold and quiet >= 6:
            events.append((i / FPS, diff))
        quiet = 0 if diff > threshold else quiet + 1
    prev = frame
for t, d in events:
    print(f'{t:7.3f}s  diff={d:5.2f}')
print(f'# {n} frames, {n / FPS:.2f}s')
