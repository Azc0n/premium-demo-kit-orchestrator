"""Restore the selected gift using its own TGS in the AVD's empty status view."""
import importlib.util
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('frames11',ROOT/'pipeline/review11/gifts/frames8.py')
r11=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r11)
from edits import ease,lead
from refresh import samples
TAKE=ROOT/'.local/create12/gifts/Android/gifts'

# Baseline of the title during the first scroll in the original AVD recording.
# Measured from the terminal 's' at display resolution, frames 31..59.
Y=(409,407.5,405,401,395,389,380,370,360,347,333,317.5,302,285,268,251,
   234,216,200,184,169,154,143,134,135,135.5,136,136,136)


class Models:
    def __init__(self):
        a=json.loads((TAKE/'assets/gifts.android.json').read_text())
        assert a['gifts'][0]==a['upgradeResult']
        assert a['statusGift']==a['upgradeResult']['slug']=='Papakha-2893'
        self.items={}
        for key,index in [('king',0),('pepe',1),('cap',2),('ruby',7)]:
            src=TAKE/a['gifts'][index]['model']['file']
            tgs=LottieAnimation.from_tgs(str(src))
            assert tgs.lottie_animation_get_totalframe()==181
            assert tgs.lottie_animation_get_framerate()==60
            self.items[key]=tgs

    def sticker(self,f,key,frame,x,y,size,alpha=1.,light=1.,below=None,right=None,particles=False):
        if size<1. or alpha<=0.:return
        # Premultiplied RGBA filtered at three times the export resolution.
        d=192
        data=self.items[key].lottie_animation_render(int(frame)%180,width=d,height=d)
        rgba=np.frombuffer(data,dtype='u1').reshape(d,d,4)[:,:,[2,1,0,3]]
        r=round(size*1.5)
        if r<2:return
        step=float(r)/3
        l=int(np.floor(x-step))-1
        t=int(np.floor(y-step))-1
        n=int(np.ceil(step*2))+4
        area=f[t:t+n,l:l+n]
        m=np.float32([[r*2/d,0,(x-l)*3-r],[0,r*2/d,(y-t)*3-r]])
        pix=cv.warpAffine(rgba,m,(n*3,n*3),flags=cv.INTER_LINEAR)
        pix=cv.resize(pix,(n,n),interpolation=cv.INTER_AREA).astype('f')
        part=area.astype('f')
        yy,xx=np.ogrid[t:t+n,l:l+n]
        weight=np.full((n,n),alpha,dtype='f')
        if below is not None:weight*=np.clip(below-yy,0.,1.)
        if right is not None:weight*=np.clip(right-xx,0.,1.)
        if particles:
            # Keep the actual AVD confetti in front of the gift and text.
            weight*=1.-ease((np.ptp(part,axis=-1)-42.)/65.)
        if isinstance(light,np.ndarray):light=light[...,None]
        rgb=pix[:,:,:3]*light-part*pix[:,:,3:]*np.float32(1./255.)
        area[:]=np.clip(part+rgb*weight[...,None]+.5,0.,255.).astype('u1')

    def swap(self,f,old,new,t,x,y,size,phase1,phase2,opacity=1.,particles=False):
        # Two trajectories centred on the same view. The incoming gift settles
        # with a slight overshoot while the old one scales out.
        p=ease(t)
        r=ease(t*1.33)
        scale=.56+.44*p+.12*np.sin(np.pi*p)
        if t<1.:
            self.sticker(f,old,phase1,x,y-2.*p,size*(1.-.34*p),(1.-p)*opacity,particles=particles)
        if t>0.:
            self.sticker(f,new,phase2,x,y+2.*(1.-r),size*scale,r*opacity,particles=particles)

    def intro(self,i,f):
        p=ease((i-32.)/24.)
        h=Y[int(np.clip(i-31,0,len(Y)-1))]
        alpha=1.-.20*lead((i-163.)/27.)
        # Clip only the content that is behind the rising sheet.
        edge=round(170.-136.*ease((i-200.)/16.)) if i>=164 else None
        self.sticker(f,'ruby',i,496.-11.*p,h,54.-8.*p,light=alpha,below=edge)

    def owner(self,i,f):
        offset=1085.*ease((i-464.)/29.)
        if 632+offset>=1202:return
        self.swap(f,'ruby','king',(i-399.)/10.,449.,632.+offset,42.,i,i-406,
                  opacity=ease((i-244.)/9.),particles=i>=406)

    def status(self,i,f):
        if i<603:
            self.swap(f,'king','cap',(i-543.)/13.,520.,444.,58.,i-476,i-542)
        else:
            self.swap(f,'cap','pepe',(i-603.)/13.,520.,444.,58.,i-542,i-602)

    def returning(self,i,f):
        p=lead((i-1086.)/42.)
        right=780.*p
        x=496.-(1.-p)*780.*.184
        if x-32.>=right:return
        light=1.-.165*(1.-p)
        self.sticker(f,'ruby',i-1139,x,409.,54.,light=light,right=right)


class Frames(r11.Frames):
    def still(self,i):
        if i==503 and hasattr(self,'preview'):
            return self.preview
        if i in (543,546,603,606) and hasattr(self,'appearance'):
            return self.appearance.frame(self.geo.crop,i-420)
        return super().still(i)

    def __call__(self,i,f):
        if i==0:self.models=Models()
        if i==465:
            src=TAKE/'out/gifts.android.en.cut.mov'
            self.appearance=type(self.src)(str(src))
            self.refresh=samples()
            self.base=self.appearance.frame(self.geo.crop,83)
        if 465<=i<503:
            # During the short dismissal the profile itself is stationary in
            # its local coordinate system. Translate the live status together
            # with the portrait and clip them against the same sheet.
            self.preview=self.base.copy()
            self.models.status(i,self.preview)
            if i>=493:
                from edits import translate
                f=translate(self.preview,x=(5,4,3,2,1,1,0,0,0,0)[i-493])
        if i==503:
            self.appearance_run=self.appearance.frames(self.geo.crop,83,212)
        if 503<=i<=714:
            f=next(self.appearance_run)
            if i in self.refresh:f[550:]=self.refresh[i][550:]
        if 687<=i<=714:
            # The foreground page clips the real status and the rest of its
            # header in one operation, preserving the AVD transition shadow.
            self.models.status(i,f)
        frame=super().__call__(i,f)
        if i<=208:
            frame=frame.copy()
            self.models.intro(i,frame)
        elif 245<=i<=480:
            frame=frame.copy()
            self.models.owner(i,frame)
        elif 503<=i<687:
            frame=frame.copy()
            self.models.status(i,frame)
        elif i>=1086:
            frame=frame.copy()
            self.models.returning(i,frame)
        return frame
