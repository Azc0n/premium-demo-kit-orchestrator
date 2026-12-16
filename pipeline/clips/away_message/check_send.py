#!/usr/bin/env python3
"""check_send.py [video] [first last] — the iOS send flight of away_message at full size.

Tiles frames first..last (default 86..106) of the normalized take (default ios/take.mp4, 1206 px wide) cropped to the
band around the composer (y 440..610 pt), labelled with the frame number, into ios/send_sheet.png; for the delivered
780-px output pass out/away_message.ios.en.mp4 (the crop is scaled). What must hold (2026-11-14, the product's flight
with the date-header fix): the field clears and the bubble leaves the field WITH its text on the same frames; no violet
fill above the field before the bubble gets there; the text never disappears behind the composer.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
video = Path(sys.argv[1]) if len(sys.argv) > 1 else here / 'ios' / 'take.mp4'
first, last = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (86, 106)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-vf', f"select='between(n\\,{first}\\,{last})'",
                    '-fps_mode', 'passthrough', f'{tmp}/f%03d.png'], check=True)
    files = sorted(Path(tmp).glob('f*.png'))
    tiles = []
    for i, f in enumerate(files):
        im = Image.open(f).convert('RGB')
        scale = im.width / 402.0
        crop = im.crop((0, int(440 * scale), im.width, int(610 * scale))).resize((603, int(170 * 1.5)))
        d = ImageDraw.Draw(crop)
        d.rectangle((0, 0, 44, 15), fill=(0, 0, 0))
        d.text((3, 2), f'f{first + i}', fill=(255, 255, 0))
        tiles.append(crop)
cols = 3
w, h = tiles[0].size
sheet = Image.new('RGB', (cols * (w + 4), ((len(tiles) + cols - 1) // cols) * (h + 4)), (50, 50, 50))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
out = here / 'ios' / 'send_sheet.png'
sheet.save(out)
print(out, len(tiles), 'frames')
