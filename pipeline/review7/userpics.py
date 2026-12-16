"""Retain the final profile and flight from i8. Use the larger av1 list pop in the lead."""
import os,sys,argparse,hashlib
from pathlib import Path
import numpy as np
import cv2 as cv

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'current'))
import ios_userpics_render as base
AV1='541b5abe4719d5d6ca9721d8d65041eea354f561c7db38a830811d1ce9c45c22'
def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
def mix(a,b,t):
    return np.clip(a+(b.astype('f')-a)*t+.5,0,255).astype('u1')
class Pop:
    def __init__(self,path,engine):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=AV1:raise ValueError('Expected av1 normalized take')
        self.av=engine.VideoSource(str(path))
        self.static=None
        self.stream=None
        right=np.array([228]*33+[252,274,294,312,326,340,352,362,370,378,382,388,390,390,394,396]+[398]*50+
                       [396,394,388,382,372,360,360,326,302,282,266,254,244,244,238,234,230,230,230,228],dtype='f')
        self.rad=(right-48)/2.
        rise=np.convolve(np.pad(self.rad,3,mode='edge'),[.025,.09,.23,.31,.23,.09,.025],'valid')
        self.wanted=np.maximum(rise,90+8*ease((np.arange(len(right))-32)/10))
        self.last=None
    def __call__(self,src,geo,i,f):
        if i==0:
            self.static=f.copy()
            self.stream=self.av.frames(geo.crop,0,116)
            for _ in range(31):
                next(self.stream)
            self.prev=self.now=next(self.stream)
        if 31<=i<=114:
            after=next(self.stream)
            q=self.now.copy()
            if 50<=i<=95:
                box=np.s_[862:1246,:438]
                q[box]=cv.addWeighted(q[box],.68,cv.addWeighted(self.prev[box],.5,after[box],.5,0.),.32,0.)
            self.prev,self.now=self.now,after
            # Match the round media portal to the measured screen edge, keeping
            # neighbouring titles at their native size and a clear gutter to the right.
            band=q[1043:1063,200:417].astype(np.int16)
            edge=np.flatnonzero(((band[:,:,0]-band[:,:,2])>16).mean(0)>.65)
            r=(201+int(edge[-1])-48)/2-1. if len(edge) else self.rad[i]-1.
            # Leave the first capital of the row below outside the circle.
            progress=ease((self.wanted[i]-100.)/75.)
            goal=self.wanted[i]-.55-8.*progress
            shift=round(2.16*max(0,goal-98))
            t=float(ease((i-30)/4)*ease((115-i)/8))
            plate=self.static.copy()
            text=plate[952:1152,250:1190].copy()
            # Measured time label starts at x=997 in the 3x capture.
            name=text[:58,:480]
            bottom=text[58:]
            plate[952:1010,250:965]=text[0,0]
            plate[1010:1152,250:1190]=text[0,0]
            plate[952:1010,250+shift:250+shift+name.shape[1]]=name
            # Transfer the final word to the next line before the first line
            # runs out of space. Use the real antialiased glyphs from this row.
            first=bottom[:65,:765]
            word=bottom[:65,765:906]
            second=bottom[65:,:161]
            x=250+shift
            plate[1010:1075,x:x+765]=first
            w=min(len(word[0]),1190-x-765)
            plate[1010:1075,x+765:x+765+w]=mix(word[:,:w],text[0,0],ease(shift/49.))
            advance=round(143*ease(shift/87.))
            if advance==143:
                plate[1074:1139,x:x+141]=mix(np.broadcast_to(text[0,0],word.shape),word,ease((shift-87)/42.))
            plate[1075:1152,x+advance:x+advance+161]=second
            # A clean background behind the online indicator prevents a green rim.
            plate[1085:1158,151:247]=text[0,0]
            y,x=np.mgrid[814:1310,:480].astype('f')
            dx=x-(48+goal);dy=y-(1053-12.*progress)
            distance=np.hypot(dx,dy)
            layer=cv.remap(q,(48+r+dx*r/goal).astype('f'),(1053+dy*r/goal).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            cover=np.clip(goal+.5-distance,0.,1.)[:,:,None]
            shadow=np.clip(1.-(np.hypot(dx,dy-19)-goal+10)/95.,0,1)
            target=plate[814:1310,:480]
            target[:]=mix(np.zeros_like(target),target,1.-.112*shadow[:,:,None]**2)
            target[:]=mix(target,layer,cover)
            f[814:1310]=mix(f[814:1310],plate[814:1310],t)
            if shift>0:
                f[951:1153,235:1190]=plate[951:1153,235:1190]
        if 445<=i<=463:
            # Keep the native dark glyphs legible as the white list moves under
            # the fixed status bar. The profile's white set remains over video.
            split=[0,4,28,90,152,242,347,442,527,590,642,678,707,723,739,752,763,775,780][i-445]
            for x0,x1 in ((139,315),(810,1116)):
                r=f[54:133,x0:x1]
                ref=self.static[54:133,x0:x1]
                if x0<320:
                    a=np.full(x1-x0,float(ease((i-447)/2.)),'f')
                else:
                    a=ease((split*1206/780-np.arange(x0,x1)+42)/52.).astype('f')
                ink=1.-ref.mean(2).astype('f')/248.
                ink=cv.dilate(np.clip(ink*8,0,1),np.ones((3,3),'u1'))
                r[:]=mix(r,ref,(a[None,:]*ink)[:,:,None])
            # Hold the edit button's neutral glass until the compose action takes its place.
            if i<=460:
                area=f[158:351,960:1184]
                diff=area[:,:,2].astype('f')-area[:,:,0]
                a=ease((diff-12)/56)*ease((461-i)/7.)
                neutral=cv.cvtColor(cv.cvtColor(area,cv.COLOR_RGB2GRAY),cv.COLOR_GRAY2RGB)
                area[:]=mix(area,neutral,(a*.87)[:,:,None])
        return f

def render(project,takes,out):
    os.environ['PATH']=str(project/'pipeline/bin')+os.pathsep+os.environ['PATH']
    sys.path.insert(0,str(project/'pipeline/tools'))
    import finish_clip as engine
    cv.setNumThreads(1)
    cmd=engine.cmd_finish
    def run(args):
        args.edit_frame=Pop(takes/'av1/animated_userpics/source/take.mp4',engine)
        return cmd(args)
    engine.cmd_finish=run
    try:return base.render(project,takes/'i8/animated_userpics',out)
    finally:engine.cmd_finish=cmd
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('--project','--takes','--out'):p.add_argument(key,type=Path,required=True)
    a=p.parse_args()
    sys.exit(render(a.project.resolve(),a.takes.resolve(),a.out.resolve()))
