#!/usr/bin/env python3
"""Polish row spacing, status strip and upper corners of the i7 native color take."""
import argparse
import os
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'current'))


def smooth(t):
    t = np.clip(t, 0., 1.)
    return t * t * (3. - 2. * t)


def mix(a, b, weight):
    return np.uint8(a + (b.astype('f') - a) * weight[..., None] + .5)


class Profile:
    """Keep the chat under the rounded sheet until the spring is seated."""

    # Clock, radio, Wi-Fi and battery cross the incoming screen at different
    # frames. The original switches Wi-Fi at gesture start, then delays the rest.
    bars = ((180,305), (820,905), (907,989), (990,1090))

    def __init__(self):
        y,x = np.mgrid[:284,:1206].astype('f')
        x = np.minimum(x,1205-x)
        self.x,self.y = x,y
        self.corner = smooth((284-x-y)/22) * np.maximum(smooth((118-x)/12),smooth((69-y)/9))
        self.ready = False

    def clear_white(self, image, base):
        top = image[:284]
        # Only the white empty backing is replaced. Both actual pages and the
        # status-bar glyphs stay outside this highlight selection.
        for edge in (slice(0,284),slice(-284,None)):
            tile = top[:,edge]
            ref = base[:,edge]
            highlight = smooth((tile.min(2).astype('f')-176.)/64.)
            if not np.any(highlight>.8):
                continue
            # Match the wallpaper dimming to the visible chat, which changes
            # with navigation depth. Exclude both the card and status glyphs.
            band = tile[:65].astype('f')
            ok = (band[:,:,1]-band[:,:,2]>24.) & (band[:,:,1]>165.)
            if ok.sum()>256:
                offset = np.median(band[ok]-ref[:65][ok],axis=0)
                ref = np.clip(ref.astype('f')+offset,0.,255.)
            cover = cv.dilate(highlight,np.ones((5,5),'u1'))
            a = np.maximum(highlight,cover*smooth((tile[:,:,1].astype('f')-149.)/38.))
            tile[:] = mix(tile,ref,a*self.corner[:,edge])

    def prepare(self, src, geo):
        self.under = src.frame(geo.crop,209)[:284].copy()
        self.chat = src.frame(geo.crop,0)[:284].copy()
        self.seated = src.frame(geo.crop,244)[:284].copy()
        self.leaving = src.frame(geo.crop,389)[:284].copy()
        self.clear_white(self.leaving,self.chat)
        self.ink = []
        for left,right in self.bars:
            patch = self.under[69:126,left:right].astype('f')
            base = np.maximum(patch[:6].mean(0),patch[-6:].mean(0))
            alpha = np.clip((.978-(patch/base).mean(2))/.978,0.,1.)
            y,x = np.mgrid[69:126,left:right].astype('f')
            self.ink.append((left,right,alpha,x + .52*(y-68.)))
        self.ready = True

    def surface(self, r, offset):
        # Continuous corner in the same shape as the captured profile.
        u = np.maximum(0.,1. - (self.x-offset)/r)
        v = np.maximum(0.,1. - self.y/r)
        signed = (1. - (u**2.85 + v**2.85)**(1./2.85))*r
        edge = min(1.5, r * .5)
        return smooth(.5 + signed / (2. * edge))

    @staticmethod
    def spacing(i,image):
        # In the native profile crop the palette comes within 7 source
        # pixels of the bio. Share the spare padding across three gaps,
        # using exact integer rows so the recorded type never resamples.
        # The left edge follows this particular i7 navigation spring.
        incoming=(1153,1018,865,770,602,526,398,346,254,218,166,147,116,104,
                  86,79,70,63,61,56,55,52,51,51,50,50,50,49)
        outgoing=(52,135,246,358,460,640,780,886,964,1024,1087,1122)
        if not 212<=i<=400:
            return
        x=incoming[i-212] if i<240 else outgoing[i-389] if i>=389 else 48
        left=x+32
        band=image[:,left:x+1078]
        band[1158:1293]=band[1164:1299].copy()
        band[1293:1339]=band[1306:1352].copy()
        body=band[:,:486]
        body[1339:1453]=body[1359:1473].copy()
        body[1453:1473]=body[1472:1473].copy()

    def __call__(self, src, geo, i, image):
        self.spacing(i,image)
        if not (210<=i<=243 or 381<=i<=418):
            return image
        if not self.ready:
            self.prepare(src,geo)
        entering = i<244
        self.clear_white(image, self.under if entering else self.chat)
        top = image[:284]
        if 230<=i<=243:
            t = smooth((i-229)/14.)
            s = self.surface(1.+260.*(1.-t),10.*(1.-t))
            a = np.maximum(s,smooth((i-240)/3.)) * smooth((i-229)/4.)
            top[:] = mix(top,self.seated,self.corner*a)
        elif 381<=i<389:
            t = smooth((i-380)/9.)
            s = 1. - self.surface(1.+260.*t,0.)
            top[:] = mix(top,self.leaving,self.corner*s)
        if i>=389 or entering:
            # Just above the glyphs the two backgrounds have opposite chroma.
            # Follow that moving boundary with the recorded glyph matte.
            line = top[68].astype('f')
            blue = np.flatnonzero(line[:,2]-line[:,0]>48.)
            border = blue[0] if len(blue) else 1300
            for left,right,alpha,position in self.ink:
                target = 254.*smooth(.5+(position-border)/42.)
                patch = image[69:126,left:right]
                current = np.median(patch[alpha>.97])
                patch[:] = np.clip(patch+(alpha*(target-current))[:,:,None]+.5,0.,255.)
        return image


def render(project, takes, dest):
    sys.path.insert(0,str(project / 'pipeline/tools'))
    os.environ['PATH'] = str(project / 'pipeline/bin')+os.pathsep+os.environ['PATH']
    import finish_clip as engine
    import ios_colors_render as original
    cv.setNumThreads(1)
    stock = engine.cmd_finish
    def finish(args):
        args.edit_frame = Profile()
        return stock(args)
    engine.cmd_finish = finish
    try:
        return original.render(project, takes / 'i7/peer_colors/source/take.mp4', dest)
    finally:
        engine.cmd_finish = stock


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path)
    p.add_argument('takes',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    sys.exit(render(args.project.resolve(),args.takes.resolve(),args.dest.resolve()))
