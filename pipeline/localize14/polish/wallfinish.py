"""Place the original, screen-registered heart burst behind the translated chat.

On new captures the heart is inserted directly before the confirmation,
so the entire tail comes from the same localized simulator. Older recordings
used a later message timestamp that moved the confirmation up. These need
an extra pass with the correct insertion position for the flying artwork.
"""
from pathlib import Path
import json
import cv2 as cv
import numpy as np

def smooth(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)

ROOT=Path(__file__).resolve().parents[3]

def stationary(seq):
    # The photo itself must stay registered as the heart flies in. A few
    # samples catch sparkle trails, so accept any two clean matches.
    card=seq[674][765:895,314:456]
    scores=[cv.matchTemplate(seq[i][759:901,308:462],card,cv.TM_CCOEFF_NORMED).max()
            for i in (719,755,780,801,833)]
    return sum(x>.84 for x in scores)>=2

def fresh():
    # Compatibility with a pre-fix timestamp in an existing translated take.
    # Read the fresh English recording directly. No exported movie is needed.
    from ios.accelerate import decode
    capture=ROOT/'.local/locale14/ios/raw/en/wallpapers'
    plan=capture/'samples.json'
    if not plan.is_file():plan=capture/'slots.json'
    if not plan.is_file():
        raise FileNotFoundError('Re-record wallpapers with now=false or capture en wallpapers first')
    indices=json.loads(plan.read_text())['mapping'][674:863]
    yield from enumerate(decode(capture/'take.raw.mp4',indices,'top'),674)

def bubble(f):
    sample=f[218:535,42:255]
    lit=(sample.min(2)>231).mean(1)
    rows=np.flatnonzero(lit>.62)
    return int(rows[-1])+218 if len(rows) else 212

class Finish:
    def __init__(self,seq):
        self.seq=seq
        self.native=stationary(seq)
        if self.native:
            print('Registered native wallpaper confirmation, localized heart animation',flush=True)
            return
        self.stream=fresh()
        # The roll back into the starting conversation is a few display
        # ticks apart on different recordings. Align it to the white reply.
        offsets=[]
        for i in range(842,851):
            y=bubble(seq[i])
            if 238<=y<=477:offsets.append((i-843)-(y-269.)/72.)
        self.offset=max(-1,min(4,round(float(np.median(offsets))))) if offsets else 1
        self.n,self.first=next(self.stream)
        assert self.n==674
        self.image=self.first
        self.localized=seq[674]
        self.zone=np.s_[660:1064,162:619]
        self.card=self.localized[self.zone].copy()
        self.orig=self.first[self.zone]
        self.full=self.card.astype('f')-self.orig.astype('f')
        self.title=np.s_[934:1040,185:595]
        self.a=self.first[self.title].astype('f')
        self.b=self.localized[self.title].astype('f')
        def text(roi):
            field=cv.morphologyEx(roi,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(17,17)))
            return np.maximum(0.,roi-cv.GaussianBlur(field,(7,7),1.6))
        self.english=text(self.a)
        self.translated=text(self.b)
        self.high=self.english-cv.GaussianBlur(self.english,(13,13),2.5)
        self.norm=float((self.high*self.high).sum())
        # Check that the registered native confirmation exists before using
        # this particular interval. Extra lines can push the photo higher.
        guide=self.first[765:895,314:456]
        match=cv.matchTemplate(self.localized[569:934,280:491],guide,cv.TM_CCOEFF_NORMED)
        if match.max()<.87:raise ValueError(('Unregistered local wallpaper card',match.max()))
        self.top=675+int(np.unravel_index(match.argmax(),match.shape)[0])-196
        print('Registered local wallpaper confirmation, return',self.top,self.offset,flush=True)
    def __call__(self,i,f):
        if self.native:return f
        if i==675:
            self.rail=f[1061:].copy()
        if i<677:return f
        # The hero animation advances on every display refresh. Only the
        # translated history advances by its measured sub-second delay.
        j=i
        if j>862:
            if self.stream is not None:self.stream.close();self.stream=None
            return f
        while self.n<j:self.n,self.image=next(self.stream)
        projected=self.image
        aligned=f
        if 839<=j<=860 and self.offset:
            aligned=self.seq[j+self.offset]
        # No part of the English message history is read onto the screen.
        # During the departure/return retain the whole translated bubble.
        if j<687:
            top=343
        elif j<840:top=211
        elif j<=842:top=max(225,bubble(aligned)+6)
        else:
            end=(269,344,418,478,520,557,581,597,609,619,626,633,638,642,645,647,649,649)
            top=max(end[min(j-843,len(end)-1)]+9,bubble(aligned)+9)
        region=projected[top:1061]
        out=f.copy()
        if aligned is not f:
            level=smooth((j-839)/3.)*smooth((860-j)/5.)
            fade=smooth((np.arange(190,top,dtype='f')-190.)/23.)[:,None,None]
            local=out[190:top]
            local[:]=np.rint(local+(aligned[190:top].astype('f')-local)*fade*level)
        out[top:1061]=region
        if 687<=j<841:
            # The localized name and presence are in the central pill.
            # Keep the propeller continuous where it passes behind it.
            out[155:212,550:696]=projected[155:212,550:696]
        brightness=(1.,.95,.83,.70,.57,.45,.32,.234,.15,.11,.067,.046,.025,.016,.01,0.)
        t=brightness[min(max(0,j-839),len(brightness)-1)]
        if j<=839:
            region=out[self.zone]
            # Real particles and trails pass in front of the same photo.
            # Suppress compression noise on the otherwise stationary plate.
            diff=cv.absdiff(projected[self.zone],self.orig).max(2)
            moving=smooth((diff.astype('f')-8.)/25.)
            moving=cv.GaussianBlur(moving,(3,3),.5)
            mask=(1.-moving)[...,None]
            region[:]=np.rint(self.card*mask+region*(1.-mask)).astype('u1')
            # A very low fire trail must never reveal an unlocalized word.
            out[935:1039,186:594]=self.localized[935:1039,186:594]
        elif j<857:
            # Replace the local translated card and its underlay as a unit.
            # At this point the burst has finished. Both layers dissolve on
            # their original exposure curve under the returning sticker.
            # The returning sticker crosses the photo. Preserve the original
            # light field and the card fade, changing only the ink. Measure
            # its strength in this exposure using the original text detail.
            region=out[self.zone]
            keep=1.-smooth((j-839.)/6.)
            tmp=region[:274].astype('f')+self.full[:274]*t*keep
            region[:274]=np.rint(tmp).clip(0,255)
            area=projected[self.title].astype('f')
            high=area-cv.GaussianBlur(area,(13,13),2.5)
            amount=np.clip((high*self.high).sum()/self.norm,0.,1.)
            if amount<.013:amount=0.
            out[self.title]=np.clip(np.rint(area+amount*(self.translated-self.english)),0,255)
        if j<839:
            out[1061:]=self.rail
        elif j<857:
            p=smooth((j-838)/18.)
            out[1061:]=cv.addWeighted(self.rail,1.-p,f[1061:],p,0.)
        if j>=860:
            # The two takes settle on the same chat and their independently
            # timed TGS phases meet on the final three frames of the move.
            p=smooth((j-859.)/4.)
            out=cv.addWeighted(out,1.-p,f,p,0.)
        return out
