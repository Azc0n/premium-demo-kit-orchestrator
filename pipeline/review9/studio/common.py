"""Native-crop editing followed by the same ring compositor and encoder as Review 5."""
import json,sys,os,hashlib,tempfile
import numpy as np
import cv2 as cv
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RAW=Path(os.getenv('REVIEW9_RAW',ROOT/'.local/review9/studio'))
PROJ=Path(os.getenv('REVIEW9_PROJECT',ROOT/'.local/current'))
sys.path[:0]=[str(PROJ/'pipeline/tools'),str(PROJ/'pipeline/review5-ios/post')]
import finish_clip as engine
cv.setNumThreads(1)
read=lambda f:json.loads(Path(f).read_text())
def write(f,v):
    Path(f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def mix(a,b,t):return cv.addWeighted(a,1-t,b,t,0)
def soft(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)
def blit(dst,src,alpha):
    if isinstance(alpha,np.ndarray) and alpha.ndim==2:alpha=alpha[:,:,None]
    dst[:]=np.rint(dst*(1-alpha)+src*alpha).clip(0,255).astype('uint8')
def render(src,out,n,taps,edit,region='top',preset='fast',extra=()):
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'taps.json'
        write(path,taps)
        cmd=['finish','--in',str(src),'--out',str(out),'--region',str(region),'--frames',str(n),
             '--taps',str(path),'--preset',preset,'--crf','12','--seam','force','--allow-seam',*extra]
        args=engine.build_parser().parse_args(cmd)
        args.edit_frame=edit
        old=engine.encoder_cmd
        def enc(*a):
            c=old(*a)
            return [*c[:-1],'-threads','5',c[-1]]
        landing=engine.tap_schedule
        def arc(tap,*args):
            states=landing(tap,*args)
            n=tap.frame
            if tap.kind=='tap' and all(k in states for k in (n-2,n-1,n)):
                # The legacy schedule holds the minimum for two refreshes.
                # Finish the contraction on contact and release on the next.
                states[n-1]=tuple((a+b)*.5 for a,b in zip(states[n-2],states[n]))
            return states
        engine.encoder_cmd=enc
        engine.tap_schedule=arc
        try:engine.cmd_finish(args)
        finally:
            engine.encoder_cmd=old
            engine.tap_schedule=landing
