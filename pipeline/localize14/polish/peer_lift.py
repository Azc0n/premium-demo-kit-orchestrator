"""Register a single native message over the chat without its source row."""
from pathlib import Path
import cv2 as cv
import numpy as np


def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def paper(frame):
    # The two captures crop the same supplied background at device scale.
    path=Path(__file__).resolve().parents[2]/'clips/wallpapers/assets/bg4/Default.png'
    src=cv.cvtColor(cv.imread(str(path)),cv.COLOR_BGR2RGB)
    bg=cv.resize(src,(782,1695))[:1170,1:781].copy()
    # Fit only the pixels of unobstructed paper. Simulator colour conversion
    # differs slightly between clients and the original PNG.
    x=bg[242:1040:5,::4].reshape(-1,3).astype('f')
    y=frame[242:1040:5,::4].reshape(-1,3).astype('f')
    good=np.max(abs(x-y),1)<22.
    x=np.c_[x,np.ones(len(x),'f')]
    for tolerance in (13.,9.,6.):
        if good.sum()<300:raise ValueError('Missing native wallpaper in name preview')
        model=np.linalg.lstsq(x[good],y[good],rcond=None)[0]
        good=np.max(abs(np.einsum('ij,jk->ik',x,model)-y),1)<tolerance
    return cv.transform(bg,model.T)


def card(f,palette=False):
    _,labels,stats,_=cv.connectedComponentsWithStats(np.uint8(f.min(2)>=241))
    choose=(stats[1:,1]>790) if palette else (stats[1:,1]<695)
    index=int(np.argmax(choose*stats[1:,4]))+1
    _,y,_,h,n=map(int,stats[index])
    if n<55000:raise ValueError(('Missing native preview',palette,n))
    mask=np.uint8(labels==index)
    xx=np.flatnonzero(mask[y+80:y+h-90].mean(0)>.23)
    bounds=np.float32([xx[0],y,xx[-1]+1,y+h])
    outline=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    cv.drawContours(mask,outline,-1,1,-1)
    # The threshold sits slightly inside the actual antialiased outline.
    cv.rectangle(mask,(int(xx[0]),y+54),(int(xx[-1]),y+h-54),1,-1)
    matte=cv.GaussianBlur(cv.dilate(mask,np.ones((3,3),'u1')).astype('f'),(5,5),.81)
    return bounds,matte


def filtered(image,sigma):
    if sigma<.24:return image
    k=max(1,round(sigma/3.5))
    small=cv.resize(image,(780//k,1170//k),interpolation=cv.INTER_AREA) if k>1 else image
    small=cv.GaussianBlur(small,(0,0),sigma/k)
    return cv.resize(small,(780,1170),interpolation=cv.INTER_CUBIC) if k>1 else small


class Lift:
    """Discard the chat's selected row before applying the preview blur.

    Use the actual localized sheet and the measured motion of the message.
    The avatar, bubble tail and preview now travel as one. The panel can
    open only below the moving message, including on Android captures in
    which the sheet originally obscured its reaction chips.
    """
    def __init__(self,t,settled):
        self.ios=t.ios
        self.first=t.frame(0)
        self.last=settled
        self.a,_=card(self.first)
        self.b,self.body=card(settled)
        self.panel,self.panel_mask=card(settled,True)
        clean=self.first.copy()
        _,y,_,bottom=self.a.astype(int)
        region=np.s_[y-5:bottom+6]
        wall=paper(clean)
        clean[region]=wall[region]
        status=102 if self.ios else 76
        clean[:status]=wall[:status]
        self.clean=clean
        self.avatar=self.b[0]-(50. if self.ios else 69.),self.b[3]-(36. if self.ios else 42.)
        yy,xx=np.ogrid[:1170,:780]
        ax,ay=self.avatar
        portrait=ease(((35. if self.ios else 45.)+.8-np.hypot(xx-ax,yy-ay))/1.5)
        self.body=np.maximum(self.body,portrait.astype('f'))
        self.blend=ease((yy-status)/25.).astype('f')
        self.glyphs=None
        if self.ios:
            # The blurred chat continues to the top of the screen. Put only
            # the clock, island and indicators over it. A strip of the native
            # backdrop would end in a horizontal line below the status bar.
            from page15 import status as status_glyphs
            self.glyphs=status_glyphs(settled)[0]
        self.share=ease((33.-np.hypot(xx-self.a[2]-(47 if self.ios else 51),
                                     yy-bottom+(26 if self.ios else 42)))/2.).astype('f')
        self.back=self.background(1.)
        self.mask=np.maximum(self.body,self.panel_mask)
        self.shade=filtered(self.panel_mask,17.)*(.045 if self.ios else .16)
        self.under=self.shadow(self.back,self.shade)

    def background(self,p):
        f=filtered(self.clean,(65. if self.ios else 29.)*p)
        gain=(.18 if self.ios else .135)*p
        return cv.convertScaleAbs(f,alpha=1.-gain,beta=255.*gain)

    @staticmethod
    def shadow(f,m):
        return cv.blendLinear(f,np.zeros_like(f),1.-m,m)

    def stable(self,frame):
        # Keep every live frame inside the card and palette. Preserve the
        # native status glyphs as well as tap ripples outside the avatar.
        m=self.mask.copy()
        if not self.ios:m[:195]=np.maximum(m[:195],1.-self.blend[:195])
        result=cv.blendLinear(frame,self.under,m,1.-m)
        if self.ios:
            self.status(result)
        else:
            # Transfer only the touch contribution. Copying the full
            # pixels from the original ring restores the hidden message
            # wherever the expanding touch crosses its old silhouette.
            q=np.s_[491:913,:362]
            delta=frame[q].astype('f')-self.last[q]
            ring=ease((delta[:,:,2]-delta[:,:,0]-1.)/6.).astype('f')
            weight=cv.GaussianBlur(ring,(7,7),1.5)*(1.-m[q])
            result[q]=np.clip(.5+result[q]+delta*weight[...,None],0.,255.).astype('u1')
        return result

    def status(self,f,strength=1.):
        area=f[:len(self.glyphs)]
        area[:]=np.rint(area*(1.-self.glyphs*strength))

    @staticmethod
    def progress(i):
        return .5-.5*np.cos(np.pi*np.clip((i-31.)/25.,0.,1.))

    def placement(self,p):
        left,top,right,_=self.a+(self.b-self.a)*p
        scale=(right-left)/(self.b[2]-self.b[0])
        return np.float32([[scale,0,left-scale*self.b[0]],[0,scale,top-scale*self.b[1]]])

    def apply(self,i,f):
        if i<=31:return f
        if i>=56:return self.stable(f)
        # The first bright edge on the largest native card tracks its
        # actual spring. Width and height depend on localized wrapping.
        _,_,stats,_=cv.connectedComponentsWithStats(np.uint8(f.min(2)>=241))
        top=int(stats[1+np.argmax((stats[1:,1]<695)*stats[1:,4]),1])
        p=float(np.clip((self.a[1]-top)/(self.a[1]-self.b[1]),0.,1.))
        if not self.ios:
            # Some AVD takes advance the row by 2 px and then 37 px on
            # successive exposures. Keep the live TGS and text, registering
            # each recorded position to one 25-frame trajectory.
            live=self.a+(self.b-self.a)*p
            p=self.progress(i)
        left,top,right,bottom=self.a+(self.b-self.a)*p
        matrix=self.placement(p)
        def project(img,warp):
            return cv.warpAffine(img,warp,(780,1170),flags=cv.INTER_LINEAR)
        def put(out,layer,m):
            return cv.blendLinear(layer,out,m,1.-m)
        blur=ease((i-31.)/22.)
        bg=self.background(blur)
        if self.ios:
            # Hand the native top edge over while the blur is still small.
            self.status(bg)
            q=float(ease((i-31.)/6.))
            if q<1.:
                m=np.broadcast_to(np.maximum(self.blend,q),(1170,780)).astype('f')
                bg=put(f,bg,m)
        else:
            m=np.broadcast_to(self.blend,(1170,780)).copy()
            bg=put(f,bg,m)
        if i<37:
            bg=put(bg,self.first,self.share*(1.-float(ease((i-31.)/6.))))
        # Both palettes settle before the first accent change. Carry the
        # actual native swatches; never crossfade a second copy of the text.
        q=float(ease((i-38.)/16.))
        if q>0.:
            size=.64+.36*q+.035*np.sin(np.pi*q)
            y=max(bottom+12.,self.panel[1]+80.*(1.-q))
            move=np.float32([[size,0.,390.*(1.-size)],[0.,size,y-size*self.panel[1]]])
            bg=self.shadow(bg,project(self.shade,move)*q)
            bg=put(bg,project(self.last,move),project(self.panel_mask,move)*min(1.,q*3.))
        # Use the whole live message interior including TGS and tap. Only
        # the perimeter and the temporarily obscured reaction strip need
        # the clean contour from the fully open native sheet.
        body=project(self.last,matrix)
        # After the Android press fades out the recording can contain two
        # overlapping exposures of the text. Carry the single settled local
        # card through the remainder of the lift and into the selections.
        if not self.ios and i>=45:
            return put(bg,body,project(self.body,matrix))
        x,y,r,b=map(round,(left,top,right,bottom))
        end=b-13
        if not self.ios:
            k=(right-left)/(live[2]-live[0])
            dx,dy=left-k*live[0],top-k*live[1]
            transform=np.float32([[k,0.,dx],[0.,k,dy]])
            f=cv.warpAffine(f,transform,(780,1170),flags=cv.INTER_CUBIC)
            if i>=36:
                # Do not clip the last pixels of the touch ring while
                # excluding any early palette that obscured the chips.
                end=min(b-78,round(k*796.+dy))
        sl=np.s_[y+12:end,x+14:r-14]
        body[sl]=f[sl]
        return put(bg,body,project(self.body,matrix))
