"""No Ads. The source is DMJDuckX2/042, the ad is the actual channel
card before the close tap. Draw it between the jaws of the sticker."""
from pathlib import Path
import sys,math,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from overlay import *
from rlottie_python import LottieAnimation

LOWER={
    'iOS':[317,317,331,361,384,412,458,496,527,552,567,578,589,594,597,599,601,604,606,608,609,610,611,611,612],
    'Android':[283,284,300,334,372,411,425,460,498,513,529,541,553,563,570,573,576]
}

def smooth(data,sigma):
    return cv.GaussianBlur(np.asarray(data,'f')[None],(11,1),sigma,borderType=cv.BORDER_REPLICATE)[0]

def paper(platform,initial,after):
    # Recover the transfer from the exposed side of the same chat. The
    # Android crop was raised 160 pixels for the bottom controls in R10.
    bg=cv.imread(str(ROOT/'pipeline/clips/no_ads/assets/bg4/Gaming.png'))[:,:,::-1]
    ios=platform=='iOS'
    if ios:
        bg=cv.resize(bg,(1210,2622))[813:,2:1208]
        bg=cv.resize(bg,(780,1170),interpolation=cv.INTER_AREA)
    else:
        bg=cv.resize(bg,(782,1696),interpolation=cv.INTER_AREA)[366:1536,1:781]
    obs=np.concatenate([initial[327:678,469:749],after[640:991,469:749]])
    src=np.concatenate([bg[327:678,469:749],bg[640:991,469:749]])
    v=np.c_[src[::3,::3].reshape(-1,3),np.ones(len(src[::3,::3].reshape(-1,3)))]
    y=obs[::3,::3].reshape(-1,3).astype('f')
    ids=abs(v[:,:3]-y).max(1)<24.
    for threshold in (12.,6.,4.):
        m=np.linalg.lstsq(v[ids],y[ids],rcond=None)[0]
        ids=(abs(np.einsum('ij,jk->ik',v,m)-y).max(1)<threshold)
    assert ids.mean()>.36
    return cv.transform(bg,m.T.astype('f'))

def card(initial,ios):
    x,y,w,h=(3,722,544,278) if ios else (4,712,582,292)
    im=initial[y:y+h,x:x+w].copy()
    # Connected white outside border includes the native bubble tail.
    border=np.uint8(im.min(2)>197)
    contours=cv.findContours(border,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    a=np.zeros((h,w),'u1')
    cv.drawContours(a,[max(contours,key=cv.contourArea)],-1,255,cv.FILLED)
    a=cv.GaussianBlur(a,(5,5),.74)
    assert (a>125).mean()>.83
    return np.dstack([im*(a[:,:,None].astype('f')/255.),a.astype('f')/255.]),(x,y,w,h)

def jaw(img,f):
    # Detect the curved dark seam in the supplied red beak. Track this
    # between smiles instead of using a constant sticker-space coordinate.
    r,g,b=img[:,:,:3].transpose(2,0,1)
    yy,xx=np.ogrid[:512,:512]
    dark=(r>76)&(r<161)&(g<38)&(b<37)&(yy>300)&(yy<427)&(xx>110)&(xx<349)
    cnt,labels,stat,cent=cv.connectedComponentsWithStats(dark.astype('u1'))
    idx=1+np.argmax(stat[1:,4])
    xmid,ymid=cent[idx]
    xmid=float(np.clip(xmid,207,254))
    ymid=float(np.clip(ymid,339,399))
    # Local fit excludes the tiny white highlight on the glasses.
    y,x=np.nonzero((labels==idx)&(np.abs(xx-xmid)<60)&(np.abs(yy-ymid)<15))
    assert x.size>75,(f,x.size)
    curve=np.polyfit(x-xmid,y,2)
    line=np.polyval(curve,np.clip(xx-xmid,-61,61)).astype('f')
    # Catch, a short second tug, swallowing and a small after-bite.
    opened=soft((f-128)/10.)*soft((160.-f)/6.)
    opened*=1.-.4*math.exp(-((f-146)/2.6)**2)
    opened+=.21*math.exp(-((f-164)/2.4)**2)
    amount=float(opened)
    if amount<.0001:return img,xmid,float(curve[-1]),None
    xnorm=(xx-xmid).astype('f')/65.
    belly=np.sqrt(np.maximum(0.,1.-xnorm*xnorm))
    q=(yy-line).astype('f')
    # Hold the bill ends together. Both lips retain their actual bevel
    # and lighting, and the original sticker's eyes/hand are untouched.
    gap=(22.+5.*np.minimum(1,xnorm))*belly*amount
    lo=gap*1.40
    hi=gap*.75
    ymap=yy.astype('f')+np.where(q<0,hi,-lo)*soft((74.-np.abs(q))/45.)
    out=cv.remap(img,np.broadcast_to(xx.astype('f'),q.shape),ymap.astype('f'),cv.INTER_CUBIC)
    mouth=soft(np.minimum(q+hi+2.,lo-q+2.)/2.)*soft(belly*9.)*min(1.,amount*10.)
    tongue=soft((q-lo*.72+7.-14.*xnorm*xnorm)/6.)*soft((1.-np.abs(xnorm))/.64)
    colour=np.float32([111,8,8,255])+tongue[:,:,None]*np.float32([119,29,17,0])
    blit(out,colour,mouth)
    mask=soft((q+hi+1.)/2.)*soft((xx-xmid+32.)/2.)
    return out,xmid,float(curve[-1]),mask

class Bite:
    def __init__(self,platform):
        self.platform=platform
        self.ios=platform=='iOS'
        path=ROOT/'pipeline/review9/droid/clips/no_ads/assets/duck-original.tgs'
        assert hashlib.sha256(path.read_bytes()).hexdigest()=='05a57009f01932e4b2d7fdb441760e9c1792a46f9c291ee5f4062db50a137050'
        self.duck=LottieAnimation.from_tgs(str(path))
        self.track=np.pad(np.float32(LOWER[platform]),(4,80),mode='edge')
        z=smooth(self.track,1.18)
        self.glide=self.track+(z-self.track)*soft((np.arange(len(z))-4)/4.)
        # Sticker phase at frame 0, size, and offset from the post above it.
        self.clock,self.side,self.left,self.drop=(19,350.,36.5,21.8) if self.ios else (24,390.,25.,11.)
        self.tone=None
    def setup(self,src,geo):
        initial=src.frame(geo.crop,123)
        after=src.frame(geo.crop,196)
        self.wall=paper(self.platform,initial,after)
        self.ad,self.rect=card(initial,self.ios)
        self.share=after[914:997,407:493].copy()
    def actor(self,f,i,bottom,*,full=False):
        ios=self.ios
        phase=(i+self.clock)%180
        k=soft((i-130.)/8.)*soft((182.-i)/12.)
        # The duck leans into the incoming sheet then pops upright on
        # the final snap. Keep the native sheet baseline during the move.
        tug=math.exp(-((i-148.)/3.7)**2)
        gulp=math.exp(-((i-161.)/3.7)**2)
        nod=math.exp(-((i-157.)/3.8)**2)
        side=self.side
        ox=self.left+6*k-9*tug+6*gulp
        oy=bottom+self.drop+6*nod-14*gulp-4*tug
        sx=side*(1.+.035*nod-.035*gulp)
        sy=side*(1.-.037*nod+.039*gulp)
        oy+=side-sy
        img=np.asarray(self.duck.render_pillow_frame(phase,width=512,height=512))
        cover=None
        if 124<=i<=168:
            img,x,y,cover=jaw(img,i)
        else:x,y=234,365
        if self.tone is not None:img=self.tone(img)
        point=(x*sx/512+ox,y*sy/512+oy)
        mat=np.float32([[sx/512,0,ox],[0,sy/512,oy]])
        y0,y1=round(oy)-4,min(round(oy+sy)+4,len(f) if full else 1006)
        if full:
            y0=max(0,y0)
            if y1<=y0:return point,None
        mat[1,2]-=y0
        crop=f[y0:y1,:460]
        px=img.astype('f')
        px[:,:,3:]/=255.
        px[:,:,:3]*=px[:,:,3:]
        sprite=cv.warpAffine(px,mat,(460,y1-y0),flags=cv.INTER_CUBIC)
        crop[:]=np.rint(np.clip(crop*(1.-np.clip(sprite[:,:,3:],0.,1.))+sprite[:,:,:3],0,255))
        if cover is None:return point,None
        matte=cv.warpAffine(cover.astype('f'),mat,(460,y1-y0),flags=cv.INTER_LINEAR,borderValue=1.)
        return point,(matte,y0)
    def eat(self,f,i,point,cover):
        if i>=158:return
        px,py=point
        x,y,w,h=self.rect
        # Top and bottom are separate curves. The near edge folds first,
        # the far edge follows with a brief delay like a strip of paper.
        grab=soft((i-123.)/15.)
        tuck=soft((i-127.)/10.)
        pull=soft((i-140.)/18.)
        pause=math.exp(-((i-148.)/2.4)**2)
        progress=pull*.8+.2*soft((i-141.)/7.)
        slip=(1.-progress)
        lift=math.sin(grab*math.pi)
        length=(1.-grab)*w+grab*slip*(359.-14.*pause)-31.*lift
        # Keep the flying edge inside the viewport at both native sizes.
        targetX=px-9.-progress*7.
        ca=x+(targetX-x)*grab+(160.-29.*grab)*lift
        cb=y+h*.5+(py-y-h*.5)*grab-22.*lift
        cb+=.08*(py-cb)*tuck+29.*lift
        # Catch from the right, leaving the eyes visible.
        cb+=14.*tuck*slip
        farY=cb+lift*2.-(31.+3.*pause)*grab*slip
        farH=h*(1.-grab)+(153.-13*pause)*grab*slip**.66
        nearH=h*(1.-tuck)+29.*tuck*(.52+.48*slip)
        lean=lift*-.093+.12*grab*slip
        # Sample the original card on a curled surface. The left clip
        # coordinate advances into the mouth while the tail is still legible.
        x0=max(0,int(ca-48))
        x1=min(780,round(ca+length+45))
        y0=max(0,int(min(cb,farY)-max(farH,nearH)*.6-50))
        y1=min(1014,round(max(cb,farY)+max(nearH,farH)*.6+56))
        yy,xx=np.ogrid[y0:y1,x0:x1]
        xx=xx.astype('f')
        yy=yy.astype('f')
        u=(xx-ca)/max(1.,length)
        for _ in range(2):
            s=np.clip(u,0.,1.)
            arch=np.sin(s*np.pi)
            middle=cb+(farY-cb)*s+arch*grab*slip*(15.+9.*math.sin((i-136.)*.47))
            u=(xx-ca+lean*(yy-middle))/max(1.,length)
        s=np.clip(u,0.,1.)
        # Flatten the lamp-lit leading lip at the beak, let the back
        # stay broad while the text and CTA disappear in reading order.
        profile=(1.-tuck)*s+tuck*(1.-(1.-s)**2.85)
        depth=np.maximum(3.,nearH+(farH-nearH)*profile)
        v=(yy-middle)/depth+.5
        srcX=(progress+slip*u)*w
        srcY=v*h
        pic=cv.remap(self.ad,srcX.astype('f'),srcY.astype('f'),cv.INTER_LINEAR)
        pic*=soft((158.-i)/4.)
        a=pic[:,:,3]
        ink=pic[:,:,:3]
        fold=(.145*np.exp(-3.*s)+.14*np.exp(-((s-.115)/.068)**2)-.043*np.exp(-((s-.28)/.095)**2))
        ink*=1.-tuck*fold[:,:,None]
        if cover is not None and i>=132:
            mat,t=cover
            hh,ww=mat.shape
            rim=cv.remap(mat,np.broadcast_to(xx,a.shape),np.broadcast_to(yy-t,a.shape),cv.INTER_LINEAR,borderValue=1.)
            hold=soft((px+46.-xx)/22.)*soft((i-132.)/5.)
            multiplier=1.-hold*(1.-rim)
            ink*=multiplier[:,:,None]
            a*=multiplier
        region=f[y0:y1,x0:x1]
        shadow=cv.GaussianBlur(a,(0,0),5.)
        shadow[:]=np.roll(shadow,5,axis=0)
        shadow[:5]=0
        region[:]=np.uint8(np.clip(.5+(region*(1-a[:,:,None]))*(1.-.19*grab*shadow[:,:,None])+ink,0,255))
    def __call__(self,src,geo,i,raw):
        if not 124<=i<=199:return raw
        if not hasattr(self,'wall'):self.setup(src,geo)
        f=raw.copy()
        idx=i-119
        b=int(self.track[idx])
        target=float(self.glide[idx])
        if abs(target-b)>.01:
            mat=np.float32([[1,0,0],[0,1,target-b]])
            # Only the video post moves. Keep the exposed wallpaper fixed.
            high=cv.warpAffine(raw[:b+18,:729],mat,(729,b+16),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            diff=cv.absdiff(raw[:b+16,:729],self.wall[:b+16,:729]).max(2)
            mask=soft((cv.dilate(diff,np.ones((13,13),'u1')).astype('f')-8.)/13.)
            blit(f[:b+16,:729],high,mask)
        y0=int(target)+3
        y1=1024 if self.ios else 1011
        y,x=np.ogrid[y0:y1,:686]
        reveal=soft((y-y0)/5.)*soft((y1-y)/9.)*soft((684-x)/12.)
        # Keep the close button's release as captured on each device.
        if i<135:
            cx,cy=(588,756) if self.ios else (631,754)
            reveal*=1.-soft((x-cx+42)/10.)*soft((y-613)/30.)
        blit(f[y0:y1,:686],self.wall[y0:y1,:686],reveal)
        if self.ios:
            yy,xx=np.ogrid[:83,:86]
            pos=target+342.5
            dist=np.hypot(xx-43.,yy-41.)
            l=round(pos-41)
            blit(f[l:l+83,407:493],self.share,soft((32.-dist)/4.))
        point,cover=self.actor(f,i,target)
        self.eat(f,i,point,cover)
        entry=1.
        leave=soft((200.-i)/6.)
        return cv.addWeighted(raw,1.-entry*leave,f,entry*leave,0.)

if __name__=='__main__':publish('no_ads',Bite)
