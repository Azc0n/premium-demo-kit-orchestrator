"""Recover the native notebook outline during the timed-status long press."""
from pathlib import Path
import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation

# Frame, left, top and side of the selected sticker at 780px. The same
# trajectory is used for all languages, including right-to-left strings.
POSES=((0,487,711,68),(0,473,686,82),(0,448,644,100),(0,435,623,112),
       (0,407,573,136),(0,377,522,158),(0,341,460,186),(0,320,423,204),
       (4,312,412,210),(4,300,389,218),(6,289,372,228),(8,282,361,234),
       (8,278,354,238),(8,275,349,240),(10,271,343,244))

class Notebook:
    def __init__(self):
        asset=Path(__file__).resolve().parents[3]/'pipeline/clips/emoji_status/assets/qr-review3/duck-15.tgs'
        self.source=LottieAnimation.from_tgs(str(asset))
        self.frames={}

    def mask(self,f,tick,top):
        # The TGS registers the moving silhouette. The motion and timing
        # come from this language's simulator exposure.
        phase,x,y,size=POSES[tick]
        if phase not in self.frames:
            self.frames[phase]=np.asarray(self.source.render_pillow_frame(phase,width=256,height=256))
        tpl=self.frames[phase]
        radius=30
        rect=f[y-radius:y+size+radius,x-radius:x+size+radius]
        patch=cv.resize(rect,(0,0),fx=.5,fy=.5,interpolation=cv.INTER_AREA)
        def score(side):
            span=side//2
            target=cv.resize(tpl,(span,span),interpolation=cv.INTER_AREA)
            res=cv.matchTemplate(patch,target[:,:,:3],cv.TM_CCOEFF_NORMED,mask=target[:,:,3])
            _,value,_,(a,b)=cv.minMaxLoc(res)
            return value,x-radius+2*a,y-radius+2*b,side
        best=max(score(size+d) for d in (-8,0,8))
        if best[0]<.73:
            best=max(best,*(score(size+d) for d in (-20,-14,14,20)))
        val,left,high,side=best
        if val<.44:raise ValueError(('Unregistered status preview',tick,round(val,2)))
        # Native sub-pixel motion can leave one-pixel ghosts from the
        # outgoing timer title on the lower edge of the paper.
        radius=6
        patch=f[high-radius:high+side+radius,left-radius:left+side+radius]
        def fine(width):
            target=cv.resize(tpl,(width,width),interpolation=cv.INTER_AREA)
            res=cv.matchTemplate(patch,target[:,:,:3],cv.TM_CCOEFF_NORMED,mask=target[:,:,3])
            _,value,_,(a,b)=cv.minMaxLoc(res)
            return value,left-radius+a,high-radius+b,width
        _,left,high,side=max(fine(side+d) for d in (-4,-2,0,2,4))
        mat=np.float32([[side/256.,0.,left],[0.,side/256.,high-top]])
        a=cv.warpAffine(tpl[:,:,3],mat,(780,1170-top),flags=cv.INTER_LINEAR)
        # On pickup, the client's old icons and glyphs briefly draw
        # *over* the paper. Restore those opaque sticker pixels from its
        # original vector asset. Keep all of the live translucent edge.
        if 5<=tick<=7:
            src=cv.warpAffine(tpl[:,:,:3],mat,(780,1170-top),flags=cv.INTER_LINEAR)
            src=cv.GaussianBlur(src,(9,9),1.55)
            coverage=cv.erode(a,np.ones((5,5),'u1')).astype('f')/255.
            coverage*=np.clip((np.arange(len(a))[:,None]+top-high-.70*side)/(.12*side),0,1)
            coverage*=np.clip((np.arange(len(a))[:,None]+top-600)/14.,0,1)
            coverage=cv.GaussianBlur(coverage,(7,7),1.25)
            f[top:]=cv.blendLinear(f[top:],src,1.-coverage,coverage)
        return cv.GaussianBlur(a,(3,3),.66).astype('f')/255.
