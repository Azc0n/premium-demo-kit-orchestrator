#!/usr/bin/env python3
"""Render the iOS peer colors demo from its lossless simulator take.

Use --project PROJECT --takes TAKES --out OUTPUT.mp4, or PROJECT TAKE.mp4 OUTPUT.mp4.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


SOURCE = "b880e875bda9e2d004e7e7a0bac73abe5465f8acc9c34694976113fcf9062764"
BATCH = "i7"
TAPS = [(72,201,499.5), (142,63.5,545.5), (250,181,520), (320,261,562)]


def blend(a, b, t):
    t = t*t*(3.-2.*t)
    return np.clip(a.astype('f')*(1.-t) + b.astype('f')*t + .5,0,255).astype(np.uint8)


def render(project, src, dst):
    if hashlib.sha256(src.read_bytes()).hexdigest() != SOURCE:
        raise ValueError('Expected the selected peer_colors/source/take.mp4')
    if src.resolve() == dst.resolve():
        raise ValueError('Choose a different destination')
    dst.parent.mkdir(parents=True, exist_ok=True)
    tools = project/'pipeline/tools'
    os.environ['PATH'] = str(project/'pipeline/bin') + os.pathsep + os.environ['PATH']
    sys.path.insert(0, str(tools))
    import finish_clip as engine

    class ColorTake(engine.VideoSource):
        def frames(self, crop, start, count):
            if start or count != 419:
                yield from super().frames(crop, start, count)
                return
            for i, frame in enumerate(super().frames(crop, start, count)):
                # Move two quiet samples ahead of the reveal into a later pause.
                # First clear movement is at frame 29, on the original spring.
                if i in (26, 27):
                    continue
                if i in (68, 70):
                    yield frame.copy()
                # The app changes the whole header's gradient in a single refresh.
                # Dissolve only this fixed area. Keep the taps, swatches and
                # native pattern reveal moving at their own recorded cadence.
                if i in (250, 320):
                    before = frame[:1132].copy()
                    origin = i
                if 250 < i < 262 or 320 < i < 332:
                    frame[:1132] = blend(before,frame[:1132],(i-origin)/12.)
                yield frame

    with tempfile.TemporaryDirectory() as tmp:
        taps = Path(tmp)/'taps.json'
        taps.write_text(json.dumps({'screen_width_pt':402, 'taps':[
            {'kind':'tap','t':i/60,'x':x,'y':y} for i,x,y in TAPS]}))
        output = Path(tmp)/'peer_colors.mp4'
        stock = engine.open_source
        try:
            engine.open_source = lambda path: ColorTake(path)
            args = engine.build_parser().parse_args([
                'finish','--in',str(src),'--out',str(output),'--region','top',
                '--frames','420','--taps',str(taps),'--preset','fast',
                '--dissolve-to-start','7','--seam','force'])
            if engine.cmd_finish(args):
                raise RuntimeError('Rendering failed')
        finally:
            engine.open_source = stock
        subprocess.run([sys.executable,tools/'finish_clip.py','verify','--in',output,
                         '--loop','--status-bar','ios','--taps',taps],check=True)
        import shutil
        shutil.copyfile(output,dst)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', type=Path, nargs='*')
    parser.add_argument('--project', type=Path)
    parser.add_argument('--takes', type=Path)
    parser.add_argument('--out', type=Path)
    args=parser.parse_args()
    if args.paths:
        if len(args.paths)!=3 or any([args.project,args.takes,args.out]):
            parser.error('Supply three paths or --project, --takes and --out')
        render(*args.paths)
    elif all([args.project,args.takes,args.out]):
        render(args.project, args.takes/BATCH/'peer_colors/source/take.mp4', args.out)
    else:
        parser.error('Supply --project, --takes and --out')
