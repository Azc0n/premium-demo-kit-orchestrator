"""Keep the iOS glass bar attached to its own navigation controller.

The capture has multiple clocks. Resample the horizontal display transform,
never the text. The status strip and the SceneKit actor are independent.
"""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'pipeline/review11/badge'))
from render import Apple,grade,badge,Join,RAW,soft,np,cv
from common import render,read,blit

class Navigation(Apple):
    def setup(self,src,geo):
        self.header=(501.89,153.18,26.8)
        self.row=(401.64,642.63,27.4)
        self.paint=Join('iOS',src,geo,self)
        self.chat=src.frame(geo.crop,0).copy()
        self.rest=self.chat[:324].copy()
        self.chats=src.frame(geo.crop,110).copy()
        badge.remove(self.chat,*self.header[:2],16.8)
        badge.remove(self.chats,*self.row[:2],16.8)
        h,w=self.chat.shape[:2]
        assert (h,w)==(1809,1206)
        # Recover the alpha of the stationary status elements from the
        # white chat list. Remove them from the two moving surfaces first.
        self.ink=np.zeros((165,w,1),np.float32)
        for l,r in [(160,314),(432,774),(796,1111)]:
            srcbar=self.chats[:165,l:r]
            a=srcbar.astype('f').mean(2)
            blank=np.maximum(a[:12].mean(0)[None,:],245.)
            k=np.clip(1-a/blank,0,1)*soft((240-a)/18)
            self.ink[:,l:r,0]=k
            mask=cv.dilate(np.uint8(k>0),np.ones((11,11),'u1'))
            for page in (self.chats,self.chat):
                q=page[:165,l:r]
                # A scanline through the material interpolates the gradient
                # under each group. The Island never slides with either page.
                y,x=np.nonzero(mask)
                for t in np.unique(y):
                    v=mask[t].astype(bool)
                    left=np.flatnonzero(~v)
                    for c in range(3):
                        q[t,v,c]=np.rint(np.interp(x[y==t],left,q[t,left,c]))
                res=cv.GaussianBlur(q,(9,25),6)
                blit(q,res,cv.GaussianBlur(mask.astype('f'),(9,9),1.6))
        self.edge=np.zeros(215,'f')
        # A continuous coloured margin lies immediately left of the voice
        # bubble in this take. Use it to register the animated sticker only.
        for i,a in enumerate(src.frames(geo.crop,0,215)):
            col=a[547:553].mean(0)
            hit=np.flatnonzero(col[:,0]-col[:,1]>33.)
            self.edge[i]=hit[0] if len(hit)>4 else w
        z=cv.GaussianBlur(self.edge[None,:],(19,1),2.05)[0]
        for a,b in [(27,71),(150,199)]:
            u=z[a:b+1]
            self.edge[a:b+1]=np.round(self.edge[a:b+1])
            assert np.all(np.diff(u)*np.sign(u[-1]-u[0])>=-.001)
        self.x=z
        self.x[27:72]=np.clip((z[27:72]-z[27])/(z[71]-z[27]),0,1)*w
        self.x[150:200]=np.clip((z[150:200]-z[199])/(z[150]-z[199]),0,1)*w
    def panel(self,i,f):
        h,w=f.shape[:2]
        shift=float(self.x[i])
        travel=shift/w
        # Parallax follows the measured .30 from the native client.
        def move(im,dx):
            return cv.warpAffine(im,np.float32([[1,0,dx],[0,1,0]]),(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        table=move(self.chats,-.30*(w-shift))
        sheet=move(self.chat,shift)
        # Preserve each new exposure of the sticker and its floating heart.
        if shift<710 and self.edge[i]<710:
            l=int(shift)+506
            strip=move(f,shift-float(self.edge[i]))
            sheet[837:1436,l:]=strip[837:1436,l:]
        # Keep a continuous iOS sheet bevel above the status line. Radius
        # vanishes with the final 90 points of travel. Shadow falls only on
        # the outgoing layer, without touching the controls on the new one.
        y,x=np.ogrid[:h,:w]
        x=x.astype('f')-shift
        radius=161*soft(min(shift/265.,1.))
        d=np.broadcast_to(x,(h,w)).copy()
        if radius>0:
            d[:162]=np.minimum(x,radius-np.hypot(np.maximum(0,radius-x),np.maximum(0,radius-y[:162].astype('f'))))
        shade=1-(.029+.095*np.exp(np.minimum(d,0)/24.))*(1-travel)**.74*soft(shift/32.)
        weight=soft((d+.94)/1.08)
        frame=np.rint((1.-weight[:,:,None])*shade[:,:,None]*table+weight[:,:,None]*sheet).astype('u1')
        frame[:165]=np.rint(frame[:165]*(1.-self.ink))
        return frame
    def __call__(self,src,geo,i,f):
        if i==0:self.setup(src,geo)
        for j,start,end in [(0,27,85),(1,149,200)]:
            if not start<=i<=end:continue
            if 27<=i<=70 or 150<=i<=198:
                f=self.panel(i,f)
            else:
                f=f.copy()
                badge.remove(f,*(self.header if i>=199 else self.row)[:2],16.8)
            if i>=199:
                # A delayed corner-radius reset occurs at 201 in this take.
                f[:165]=self.rest[:165]
            # Approach the moving capsule from below its free right edge.
            # The counter-arc clears the label as the star passes it.
            phase=np.clip((i-152)/37. if j else (i-27)/12.,0.,1.)
            bend=(106. if j else 42.)*np.sin(phase*np.pi)**2
            height=100.*np.sin(np.clip((i-150)/34.,0.,1.)*np.pi)**2 if j else 0.
            handoff=(self.header[0]+bend,self.header[1]+height,self.header[2])
            self.paint(f,self.dest,j,i-start,handoff,self.row)
            break
        return f

if __name__=='__main__':
    p=root/'.local/create12/badge/profile_badge'
    p.mkdir(parents=True,exist_ok=True)
    for rel in ['source','script.json','current-taps.json','slots.json']:
        if not (p/rel).exists():(p/rel).symlink_to(RAW/'iOS/profile_badge'/rel)
    # Reuse the original lossless normalized simulator exposures if present.
    existing=root/'.local/create11/badge/profile_badge/sample.mp4'
    if not (p/'sample.mp4').exists() and existing.is_file():(p/'sample.mp4').symlink_to(existing)
    edit=grade.Grade(p,root/'.local/create12/final/iOS')
    if not (p/'sample.mp4').is_file():grade.encode(p,read(p/'slots.json'),p/'sample.mp4')
    render(p/'sample.mp4',edit.output,edit.n,edit.taps,Navigation('iOS',RAW/'star'),edit.region)
