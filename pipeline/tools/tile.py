#!/usr/bin/env python3
"""tile.py <video> <first> <last> <out.png> [--cols N] [--width PX] [--crop x0,y0,x1,y1] [--step K]

Frame sheet for accepting a take by eye: frames first..last (every K-th) of <video>, each labelled with its frame
number (the clip's own numbering, frame 0 = first frame of the file), optionally cropped to a box given in fractions
of the frame (0..1, e.g. --crop 0,0.05,1,0.25 for the top band), scaled to --width px per tile, --cols per row.
The ffmpeg here has no drawtext, so the labels are drawn with PIL.
Run with tmessages-beta-private/.scratch/venv/bin/python3 (PIL + numpy).
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('video')
ap.add_argument('first', type=int)
ap.add_argument('last', type=int)
ap.add_argument('out')
ap.add_argument('--cols', type=int, default=10)
ap.add_argument('--width', type=int, default=260)
ap.add_argument('--crop', default=None, help='x0,y0,x1,y1 as fractions of the frame')
ap.add_argument('--step', type=int, default=1)
args = ap.parse_args()

with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', args.video, '-vf',
                    f"select='between(n\\,{args.first}\\,{args.last})'", '-fps_mode', 'passthrough', f'{tmp}/f%04d.png'],
                   check=True)
    files = sorted(Path(tmp).glob('f*.png'))
    tiles = []
    for i, f in enumerate(files):
        n = args.first + i
        if (n - args.first) % args.step:
            continue
        im = Image.open(f).convert('RGB')
        if args.crop:
            x0, y0, x1, y1 = (float(v) for v in args.crop.split(','))
            im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        h = int(round(im.height * args.width / im.width))
        im = im.resize((args.width, h), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 34, 14), fill=(0, 0, 0))
        d.text((2, 1), str(n), fill=(255, 255, 0))
        tiles.append(im)
    if not tiles:
        raise SystemExit('no frames')
    cols = min(args.cols, len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    w, h = tiles[0].size
    sheet = Image.new('RGB', (cols * w + (cols - 1) * 2, rows * h + (rows - 1) * 2), (40, 40, 40))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * (w + 2), (i // cols) * (h + 2)))
    sheet.save(args.out)
    print(f'{len(tiles)} frames -> {args.out} ({sheet.width}x{sheet.height})')
