#!/usr/bin/env python3
"""Rebuild and verify iOS Saved Tags from the normalized i11 simulator capture.

Use --project PROJECT --takes TAKES --out OUTPUT.mp4, or PROJECT TAKE.mp4 OUTPUT.mp4.
Gesture coordinates from the capture are embedded below. Requires FFmpeg.
"""
import cv2 as cv
import numpy as np
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = "fbffcb8f1594792a3858bf4a83ea2d2319ef4ac87720337111cca089fdf3030a"


def focus_change(a,b,i):
    # The Anniversary bubble belongs to both lists. Keep it stationary as
    # the results above it change. The native search bar, tags and touch
    # continue playing from their own capture. Focus leaves the outgoing
    # rows just before each incoming row begins to resolve.
    y0,y1=477,1487
    def smooth(x):
        x=np.clip(x,0.,1.)
        return x*x*(3.-2.*x)
    t=i/17.
    y=np.arange(y1-y0,dtype='f')/(y1-y0)
    # A slight stagger from the selected filter toward the matched message.
    local=np.clip((t-.28*y)/.72,0,1)
    q=smooth((local-.21)/.55)[:,None,None]
    def soften(image,loss):
        f=image[y0:y1]
        # Edge strips at the boundary of the stationary bubble are wallpaper.
        blurred=cv.GaussianBlur(f,(31,31),6.7,borderType=cv.BORDER_REFLECT_101)
        return f.astype('f')+(blurred.astype('f')-f)*loss[:,None,None]
    source=soften(a,smooth(local/.50))
    target=soften(b,smooth((1.-local)/.50))
    result=a[y0:].copy()
    result[:y1-y0]=np.clip(source+(target-source)*q+.5,0,255).astype('u1')
    return result


def render(project, src, dst):
    cv.setNumThreads(1)
    if hashlib.sha256(src.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Expected i11/saved_tags/source/take.mp4")
    if dst.resolve() == src.resolve():
        raise ValueError("Choose a separate destination")
    dest = dst.parent
    dest.mkdir(exist_ok=True, parents=True)
    # Match each ring to the first visible reaction. Both filter gestures
    # are on the centered green check measured in the i11 capture.
    taps = {"screen_width_pt": 402, "taps": [
        {"kind": "tap", "t": 59/60, "x": 201, "y": 213},
        {"kind": "press", "t": 99/60, "x": 233, "y": 560.7, "hold": .4},
        {"kind": "tap", "t": 206/60, "x": 229, "y": 147},
        {"kind": "tap", "t": 259/60, "x": 364, "y": 86},
        {"kind": "tap", "t": 387/60, "x": 213, "y": 138},
        {"kind": "tap", "t": 477/60, "x": 213, "y": 138},
    ]}
    env = dict(os.environ)
    env["PATH"] = str(project / "pipeline/bin") + os.pathsep + env["PATH"]
    cmd = [sys.executable, str(project / "pipeline/tools/finish_clip.py")]
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        path = Path(tmp) / "taps.json"
        path.write_text(json.dumps(taps))
        out = Path(tmp) / "saved_tags.mp4"
        # The last 6 frames have <1 pt of residual settling. Ease into
        # the first frame here instead of resetting the list in one step.
        os.environ["PATH"] = env["PATH"]
        sys.path.insert(0, str(project / "pipeline/tools"))
        import finish_clip as engine

        class TagsTake(engine.VideoSource):
            def frames(self, crop, start, count):
                if start or count != 600:
                    yield from super().frames(crop, start, count)
                    return
                plain=self.frame(crop,385)
                tagged=self.frame(crop,416)
                glass=self.frame(crop,257)[173:322].copy()
                # Shift the stationary release and scroll samples into the
                # adjacent rests. The recorded spring remains intact.
                for i, frame in enumerate(super().frames(crop, start, count)):
                    # Avoid a three-frame hole in the glass around Saved Messages
                    # when the search field replaces the title and avatar.
                    if 259<=i<=263:
                        t=(i-258)/6
                        t=t*t*(3.-2.*t)
                        frame[173:322]=cv.addWeighted(glass,1-t,frame[173:322],t,0.)
                    if 388 <= i <= 411:
                        frame[477:] = focus_change(plain,tagged,min(17,i-388)) if i<405 else tagged[477:]
                    if 478 <= i <= 503:
                        frame[477:] = focus_change(tagged,plain,min(17,i-478)) if i<495 else plain[477:]
                    if i in (207, 299, 349):
                        continue
                    if i in (244, 295, 366):
                        yield frame.copy()
                    yield frame

        # Finish contracting the ring on the touch frame over a still list.
        # Preserve the real release and the first visible response to the tap.
        schedule = engine.tap_schedule
        def land(tap, *args):
            states = schedule(tap, *args)
            t = tap.frame
            if tap.kind == 'tap' and t in (387, 477):
                states[t-1] = tuple((a+b)*.5 for a,b in zip(states[t-2], states[t]))
            return states

        engine.tap_schedule = land
        stock = engine.open_source
        try:
            engine.open_source = lambda path: TagsTake(path)
            args = engine.build_parser().parse_args([
                "finish", "--in", str(src), "--out", str(out), "--taps", str(path),
                "--frames", "601", "--region", "top", "--seam", "force",
                "--preset", "fast", "--dissolve-to-start", "6"])
            if engine.cmd_finish(args):
                raise RuntimeError("Rendering failed")
        finally:
            engine.open_source = stock
            engine.tap_schedule = schedule
        subprocess.run([*cmd, "verify", "--in", out, "--loop", "--status-bar", "ios",
                        "--taps", path], env=env, check=True)
        out.replace(dst)


if __name__ == '__main__':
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
        render(args.project, args.takes/'i11/saved_tags/source/take.mp4', args.out)
    else:
        parser.error('Supply --project, --takes and --out')
