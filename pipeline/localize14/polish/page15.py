"""Register the two moving native iOS pages independently of the sticker clock."""
import cv2 as cv
import numpy as np

# Interior of the white card, in page coordinates. Include the leading
# edge of @ (x=64), the entire QR glyph (to x=715) and their antialiasing
# in the native colour exclusion, even as the page slides off screen.
NATIVE_CARD=np.s_[752:941,48:732]

# Leading edge and parallax sampled at 60 Hz in the English review.
IN=(778,760,726,682,628,560,478,389,311,251,201,156,118,89,67,52,40,30,22,16,11,8,6,4,2.8,1.9,1.23,.71,.32,.08,0)
OUT=(8,32,75,133,202,282,366,449,520,578,625,663,695,718,736,750,760,767,772,775,777,778.5,779.5,780)
def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
def translate(frame,x):
    if abs(x)<.01:return frame
    return cv.warpAffine(frame,np.float32([[1,0,x],[0,1,0]]),(frame.shape[1],len(frame)),
        flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
def status(frame):
    # Isolate the monochrome native clock, camera, WiFi and battery by the
    # difference from the high-key chat wallpaper. Preserve antialiased edges.
    band=frame[:105].astype('f')
    opacity=np.zeros((105,780,1),'f')
    clean=band.copy()
    for x0,x1,y0,y1 in ((106,207,38,87),(278,503,14,105),(520,719,38,87)):
        box=band[y0:y1,x0:x1]
        a=band[y0-3:y0,x0:x1].mean(axis=0,keepdims=True)
        b=frame[y1:y1+3,x0:x1].mean(axis=0,keepdims=True)
        interp=np.linspace(0.,1.,y1-y0,dtype='f')[:,None,None]
        sky=a+(b-a)*interp
        alpha=np.clip(1.-box.mean(2)/np.maximum(sky.mean(2),1.),0.,1.)
        alpha*=np.clip((alpha-.043)*21.,0.,1.)
        opacity[y0:y1,x0:x1,0]=alpha
        mask=cv.dilate((alpha>.01).astype('u1'),np.ones((4,4),'u1'))
        clean[y0:y1,x0:x1]=np.where(mask[...,None]>0,sky,box)
    return opacity,np.uint8(np.rint(clean))
def sky(frame):
    # A clean strip immediately above the buttons has no moving controls.
    return cv.resize(frame[103:109],(780,105),interpolation=cv.INTER_LINEAR)
def locate(f,closing):
    r,g,b=cv.split(f[116:146].astype('i2'))
    keep=(b-r>30)&(g-r>30) if closing else (b-r>45)&(b-g>25)
    cols=np.flatnonzero(keep.mean(0)>.66)
    if len(cols)<2 or cols[-1]<762:return 780
    return int(cols[0])
class Pages:
    def __init__(self,t,edit,shots):
        self.edit=edit
        self.still=(t.frame(208),t.frame(414))
        self.sky=(None,status(self.still[1])[1])
        self.start(self.still[0])
        first=shots[241].copy()
        last=t.frame(378).copy()
        edit.profile.exit(last)
        self.page=(first,last)
        self.page_sky=(sky(first),sky(last))
        self.tabs=[]
        for f in t.stream(209,242):
            edge=locate(f,False)
            self.tabs.append((edge,f[925:,edge:].copy()))
        self.light=np.full((105,780,1),255.,'f')
        self.light[:,240:517]=0.
        self.rows,self.cols=np.ogrid[:126,:780]
    def start(self,opening):
        # The glyphs and the sky behind them come from the same finished
        # preview, including its extended blur.
        self.still=(opening,self.still[1])
        self.opacity,sky=status(opening)
        self.sky=(sky,self.sky[1])
    def apply(self,i,f):
        close=i>=390
        x=(OUT[i-390] if close else IN[i-209])
        raw=locate(f,close)
        step=int(round(x))
        strength=(780.-x)/780.
        bg=self.still[close].copy();bg[:105]=self.sky[close]
        bg=translate(bg,-.30*(780.-x))
        # The native screenshot of the backing chat supplies the exposed
        # strip, so no grid or text is resampled from the incoming profile.
        # Use the current native frame for the full foreground, and the
        # matching clean recording at rest for any newly exposed edge.
        fg=self.page[close].copy();fg[:105]=self.page_sky[close]
        if raw<774:
            if close:self.edit.profile.exit(f)
            width=780-raw
            if width>=84:
                y1,y2=333,917
                w=min(375,width-15)
                m=cv.matchTemplate(f[y1:y2,max(0,raw-9):min(780,raw+w+10)],fg[y1:y2,:w],cv.TM_CCOEFF_NORMED)
                if m.max()>.76:raw=max(0,raw-9)+int(m.argmax())
            w=min(780-raw,780-step)
            if w>0:
                if raw>0:
                    fg[105:,1:w]=f[105:,raw+1:raw+w]
                else:fg[105:,:w]=f[105:,:w]
        if not close and raw>step+1:
            for edge,strip in self.tabs[i-209:]:
                if edge<=step+1:
                    width=min(strip.shape[1],780-step)
                    fg[925:,:width]=strip[:,:width]
                    break
        if not close and i>229:
            # At rest UIKit snaps to the nearest physical pixel. Keep the
            # moving hand, but register the text and chips against the final
            # clean exposure before doing the subpixel shift.
            mix=ease((i-229.)/9.)
            live=fg[self.edit.profile.wave].copy()
            cv.addWeighted(fg[105:],1.-mix,self.page[0][105:],mix,0.,dst=fg[105:])
            fg[self.edit.profile.wave]=live
        if x!=step:fg=translate(fg,x-step)
        # Native rounded upper corners, with no rounding at the lower crop.
        u,v=self.cols-x+.5,self.rows+.5
        radius=114.
        mx=np.maximum(0.,np.maximum(radius-u,u+radius-780.))
        my=np.maximum(0.,radius-v)
        matte=ease((radius+1.5-np.hypot(mx,my))/3.)
        gain=1.-.105*ease(strength)
        bg=cv.convertScaleAbs(bg,alpha=gain)
        if step>0:
            shadow=np.clip((self.cols[:,:step]-step+38.)/38.,0.,1.)**2
            bg[:,:step]=np.rint(bg[:,:step]*(1.-.045*shadow[:,:,None]))
        if step<780:
            old=bg[:126,step:].copy()
            bg[:,step:]=fg[:,:780-step]
            bg[:126,step:]=np.rint(old+(bg[:126,step:].astype('f')-old)*matte[:,step:,None])
        white=1.-ease((i-392.)/2.) if close else ease((i-219.)/2.)
        bg[:105]=np.rint(bg[:105]*(1.-self.opacity)+self.light*white*self.opacity)
        if not close and i>229:
            # Native rounded corners reveal a narrow wedge of wallpaper.
            # Ease the static status area into the exact resting exposure.
            mix=ease((i-229.)/10.)
            cv.addWeighted(bg[:105],1.-mix,self.page[0][:105],mix,0.,dst=bg[:105])
        if close and i>407:
            mix=ease((i-407.)/6.)
            cv.addWeighted(bg[:105],1.-mix,self.still[1][:105],mix,0.,dst=bg[:105])
        return bg
