# sheet.py <outdir> [y0pt y1pt] — crops of the slowed-flight screenshots, labelled with the flight time
import json, sys, os
from PIL import Image, ImageDraw

out = sys.argv[1]
y0, y1 = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (470.0, 610.0)
d = json.load(open(os.path.join(out, 'shots.json')))
shots = [s for s in d['shots'] if s['flightT'] is not None and s['flightT'] > -0.02]
shots = shots[:40]
crops = []
for s in shots:
    im = Image.open(os.path.join(out, s['file'])).convert('RGB')
    c = im.crop((0, int(y0 * 3), im.width, int(y1 * 3))).resize((im.width // 3, int((y1 - y0))))
    dr = ImageDraw.Draw(c)
    dr.rectangle((0, 0, 150, 14), fill=(0, 0, 0))
    dr.text((2, 1), '%s  ft=%.3f' % (s['file'][5:10], s['flightT']), fill=(255, 255, 0))
    crops.append(c)
cols = 4
w, h = crops[0].size
sheet = Image.new('RGB', (cols * (w + 4), ((len(crops) + cols - 1) // cols) * (h + 4)), (40, 40, 40))
for i, c in enumerate(crops):
    sheet.paste(c, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
sheet.save(os.path.join(out, 'sheet.png'))
print(len(crops), 'crops', sheet.size, d['marks'])
