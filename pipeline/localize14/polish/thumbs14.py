"""Refit Review 13 thumb tracks to typographic reflow, without resampling TGS time."""
import json
import cv2 as cv
import numpy as np
from effects.hands import Hands
from hand_detail import NativeHands,apply_android

def locate(f,x,y,gap,dy):
    # Find paired gold marks. The top and bottom fingers move in opposite directions.
    left=int(x-60);top=max(0,int(y+dy-150))
    area=f[top:int(y+dy+150),left:int(x+gap+60)].astype('f')
    r,g,b=cv.split(area)
    mask=((r-b>90)&(g-b>50)).astype('u1')
    _,_,s,_=cv.connectedComponentsWithStats(mask)
    dots=[(left+l+w*.5,top+t+h*.5) for l,t,w,h,n in s[1:] if 250<n<2500 and 20<w<70 and 18<h<70]
    pairs=[(abs(a-x)+abs(c-x-gap)+abs(.5*(b+d)-y-dy)*.34,.5*(b+d)-y,.5*(a+c-gap)-x)
           for a,b in dots for c,d in dots if abs(c-a-gap)<14 and abs(a-x)<25 and abs(b-d)<16]
    if not pairs:raise ValueError(('No paired thumb graphics',dots,x,y,gap,dy))
    _,offset_y,offset_x=min(pairs)
    return offset_y,offset_x

class Edit(Hands):
    def __init__(self,t):
        super().__init__('iOS' if t.ios else 'Android')
        self.lang=t.code
        self.edited=0
        if self.ios:
            from track14 import PickerMotion
            self.motion=PickerMotion(t)
            tap=json.loads((t.raw/'taps.json').read_text())
            offset=(tap['taps'][1]['y']-369)*780/tap['screen_width_pt']
            measured,_=locate(t.frame(120),104,716,85,offset)
            if abs(measured-offset)>9:raise ValueError((offset,measured))
            from reprise15 import Reprise
            self.reprise=Reprise(t,offset)
            self.a=self.b=(offset,0.)
            self.hands=NativeHands(t,offset)
        else:
            from grid14 import Picker
            from reprise15 import AndroidReprise
            self.reprise=AndroidReprise(t)
            from effects15 import Preview
            # The native tray can move by a full line when a localized draft
            # reflows. Validate the touch coordinate against the settled art.
            touch=json.loads((t.raw/'out/effects.android.en.taps.json').read_text())
            offset=round((touch['taps'][1]['y']-144)*780/touch['screen_width_pt'])
            measured,_=locate(t.frame(169),139,279,77,offset)
            if abs(measured-offset)>6:raise ValueError((t.code,offset,measured))
            self.preview=Preview(t,offset)
            from track14 import GridMotion
            self.motion=GridMotion(t)
            self.picker=Picker(t,offset)
            from android.effect_motion import Palette
            self.grid=Palette(t,self.picker)
            from android.effect_glass import StatusGlass
            self.status=StatusGlass(t.frame(0))
            from android.effect_anchor import Anchor
            # Prepare both hands once, before the first compact exposure.
            self.active=139.,279.+offset,77.,1.,0
            ready=super().__call__(None,None,110,self.preview.menu.copy())
            apply_android(110,ready,self.active)
            self.anchor=Anchor(t,self.grid,self.preview,offset,ready)
            self.a,self.b=(offset,0.),(0.,0.)
        self.notes='Review 13 thumb-up/down optical scale, native picker and TGS timing. Measured picker offsets (y,x) %s / %s.'%(self.a,self.b)
        self.notes+=self.reprise.notes
        self.notes+=(" Native full-resolution hands sampled from the original VFR time map." if self.ios else " Original TGS at the recorded optical size.")
        if not self.ios:self.notes+=' '+self.picker.report+' Native press F56, progressive blur before the preview, localized spring and the same AVD keyboard behind live particles.'
        if not self.ios:
            self.notes+=' Draft anchored below both picker states. Same-day messages, progressive status glass and round video controls. Fully populated palette with the iOS scroll curve and native TGS registration.'
        if not self.ios and self.preview.lift:
            self.notes+=' Continuous composer expansion on native typing frames '+str(sorted(self.preview.lift))+'.'
    def track(self,i):
        return self.active
    def __call__(self,i,f):
        f=self.reprise.apply(i,f)
        if self.ios:
            self.motion.add(i,f)
        else:
            f=self.preview.apply(i,f)
            if 65<=i<=143:
                x,y,gap,w,top=super().track(i)
                self.active=x,y+self.a[0],gap,w,top
            else:
                self.active=self.picker.thumb(i,f)
        if self.ios:
            out=self.hands.apply(i,f)
        else:
            out=super().__call__(None,None,i,f)
            apply_android(i,out,self.active)
        if out is not f and not np.array_equal(f[:900,:320],out[:900,:320]):self.edited+=1
        if not self.ios:
            from android.effect_glass import apply_frame
            out=apply_frame(i,self.picker(i,out),self.lang)
            out=self.grid.apply(i,out)
            self.status.apply(i,out)
            out=self.anchor.apply(i,out)
            self.motion.add(i,out)
        return out
    def check(self):
        assert self.edited>250,self.edited
        self.motion.check()
