#!/usr/bin/env python3
"""frame0_ios.py <take.raw.mp4> [menu_clip_time]: frame 0 of the infinite_reactions iOS take, found from the first big
whole-screen change (the message menu opening; clip time 0.981 s in take ir_ios_s3_1 with press 0.45 / hold 0.6), since
normalize's own anchor search fails on this never-still screen. Prints the --frame0 value."""
import subprocess, sys
import numpy as np
raw = sys.argv[1]
menu = float(sys.argv[2]) if len(sys.argv) > 2 else 0.981
ts = [float(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time", "-of", "csv=p=0", raw], capture_output=True, text=True).stdout.split()]
data = subprocess.run(["ffmpeg", "-v", "error", "-i", raw, "-vf", "scale=100:217", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
fr = np.frombuffer(data, np.uint8).reshape(-1, 217, 100).astype(int)
for i in range(1, min(len(ts), len(fr))):
    if ts[i] > 1.0 and np.abs(fr[i] - fr[i - 1]).mean() > 3.0:
        print("%.3f" % (ts[i] - menu))
        sys.exit(0)
sys.exit("no menu opening found")
