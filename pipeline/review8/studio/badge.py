from common import *
from flight8 import paint,N,ease
def remove(f,cx,cy,r,transpose=False):
    # Extend the continuous background at the badge location, including
    # translucent glass. Sample either side of the icon along the quieter axis.
    h,w=f.shape[:2]
    s=w/780
    cx,cy,r=round(cx*s),round(cy*s),round(r*s)
    if transpose:f,cx,cy,h,w=f.transpose(1,0,2),cy,cx,w,h
    a,b=max(0,cx-r),min(w,cx+r+1)
    if a>=b:return
    yy,xx=np.ogrid[-r:r+1,a-cx:b-cx]
    mask=soft((r-np.maximum(abs(xx),abs(yy)))/max(1.,2.1*s))
    patch=f[cy-r:cy+r+1,a:b]
    t=np.float32((yy+r)/(r*2))[:,:,None]
    bg=f[cy-r:cy-r+1,a:b]*(1-t)+f[cy+r:cy+r+1,a:b]*t
    blit(patch,bg,mask)
def edge(f):
    w=f.shape[1]
    band=f[round(w*.135):round(w*.145)].mean(0)
    u=np.flatnonzero((band[:,0]-band[:,1]>32)&(band[:,1]<213))
    return u.min()*780/w if u.size>10 else 780
def slide(f,dx,pivot,y0,factor=0):
    # Correct pacing without averaging letters across frames. Status icons stay pinned.
    if abs(dx)<.08:return f
    h,w=f.shape[:2]
    s=w/780
    x=np.arange(w,dtype='f')
    y=np.arange(h,dtype='f')[:,None]
    vx=soft(np.minimum(x,w-1-x)/(max(24,abs(dx)*2)*s))
    vy=soft((y-y0*s)/(15*s))
    component=factor+(1-factor)*soft((x/s-pivot+17)/18)
    X=x-dx*s*vx*vy*component
    return cv.remap(f,X.astype("f"),np.broadcast_to(y,(h,w)),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
def adjust(trace):
    smooth=np.convolve(np.pad(trace,4,mode='edge'),np.array([1,8,28,56,70,56,28,8,1])/256.,'valid')
    return smooth-trace

class Flight:
    def __init__(self,osname,dest):
        self.ios=osname=='iOS'
        self.dest=dest
        self.header,self.row=((501.9,153.0,26),(401.65,642.8,27)) if self.ios else ((452.5,137.7,24),(367.3,706.6,23))
        self.start=(27,149) if self.ios else (86,186)
        self.delta=None
    def __call__(self,src,geo,i,f):
        for j,offset in enumerate(self.start):
            n=i-offset
            if not 0<=n<=N[j]:continue
            if self.ios:
                return self.ios_frame(src,geo,i,f,j,n)
            e=edge(f)
            # Hand off at the exact measured size and colour of each badge.
            alpha=ease(min(n,N[j]-n)/1.2)
            native=f.copy() if alpha<1 else None
            x,y,h=self.header
            u,v,k=self.row
            if e < 780-x+17:remove(f,x+e,y,16)
            if e>u+17:remove(f,u,v,16)
            elif e>u-16:
                # The icon enters from behind the live sheet.
                cut=round(e)-1
                buf=f.copy()
                remove(buf,u,v,16)
                f[:,:cut]=buf[:,:cut]
            if self.delta is None:
                trace=[]
                for a in src.frames(geo.crop,0,242):trace.append(edge(a))
                self.delta=adjust(np.array(trace))
            dx=self.delta[i]
            if native is not None:native=slide(native,dx,e,58)
            f=slide(f,dx,e,58)
            paint(f,self.dest,j,n,self.header,self.row)
            if native is not None:f=mix(native,f,alpha)
            break
        return f
    def ios_frame(self,src,geo,i,f,j,n):
        if self.delta is None:
            self.edges=np.array([edge(a) for a in src.frames(geo.crop,0,215)])
            self.delta=adjust(self.edges)
        e=self.edges[i]
        # In iOS the header is an independent live glass transition. Track its
        # native star instead of assuming that it shares the page translation.
        buf=f.copy()
        w=f.shape[1]
        s=w/780
        # The list title and the glass chat title have independent native
        # transitions. Fade 'Chats' while the bar is still white. Track the
        # few remaining exposed letters up to the incoming capsule edge.
        if 153<=i<=169:
            bounds=[(538,674),(530,666),(521,657),(510,646),(498,634),
                (485,621),(471,607),(456,592),(429,522),(402,464),
                (388,440),(371,413),(346,374),(323,351),(303,336),
                (294,327),(279,309)]
            l,r=bounds[i-153]
            patch=buf[219:294,l-9:r+5]
            mask=np.zeros(patch.shape[:2],np.uint8)
            dark=(patch.max(axis=2)<204)&(np.ptp(patch,axis=2)<15)
            mask[17:60,5:-4]=dark[17:60,5:-4]
            mask=cv.dilate(mask,np.ones((3,3),'u1'))
            background=cv.inpaint(patch,mask,4,cv.INPAINT_NS)
            v=soft((i-152)/8.)
            if v<1:
                front=cv.GaussianBlur(patch,(17,17),.1+v*3.)
                patch[:]=mix(front,background,v)
            else:
                patch[:]=background
        if i<37 or i>156:
            # The spring on the glass title may be one or two vsyncs out
            # of step with the edge of the sheet. Locate its blue ink over
            # the whole path. Do not key out the username or the online line.
            y=153
            x0,x1=round(386*s),round(545*s)
            y0,y1=round(128*s),round(179*s)
            roi=buf[y0:y1,x0:x1]
            r,g,b=roi.astype('i2').transpose(2,0,1)
            ink=((b-g>13)&(b-r>16)&(b>125)).astype('uint8')
            _,labels,boxes,_=cv.connectedComponentsWithStats(ink)
            if len(boxes)>1:
                l,t,width,height,area=boxes[1+np.argmax(boxes[1:,4])]
                x=(x0+l+width*.5)/s
                y=(y0+t+height*.5)/s
                if area>13*s*s and width<48*s and height<49*s:
                    # For a blurred star avoid clipping its faint perimeter.
                    span=round(20*s)
                    cx,cy=round(x*s),round(y*s)
                    patch=buf[cy-span:cy+span+1,cx-span:cx+span+1]
                    yy,xx=np.ogrid[-span:span+1,-span:span+1]
                    matte=soft((span-np.hypot(xx,yy))/(4.3*s))
                    u=(yy.astype('f')/(2.*span)+.5)[:,:,None]
                    backing=patch[:1]*(1.-u)+patch[-1:]*u
                    blit(patch,backing,matte)
        u,v,k=self.row
        pos=u-.30*(780.-e)
        if e>pos-16:
            limit=round(e*s)-2
            remove(buf,pos,v,17)
            if e<pos+18:
                y0,y1=round((v-19)*s),round((v+19)*s)
                buf[y0:y1,limit:]=f[y0:y1,limit:]
        alpha=ease(min(n,N[j]-n)/1.2)
        paintAlpha=alpha
        correct=slide(buf,self.delta[i],e,94,.30)
        paint(correct,self.dest,j,n,self.header,self.row)
        if paintAlpha>=1:return correct
        return mix(slide(f,self.delta[i],e,94,.30),correct,paintAlpha)
def build(platform,src,touch,stars,out):
    taps=read(touch)
    setter=Flight(platform,stars)
    if platform=='Android':
        # Centre the contact on the name in the tapped cell.
        taps['taps'][1].update(x=157.0,y=367.0)
    else:
        taps['taps'][0].update(t=26/60,x=34.,y=86.)
        taps['taps'][1].update(t=150/60,x=157.,y=339.)
    render(src,out,300,taps,setter)
if __name__=='__main__':build(sys.argv[1],*[Path(x)for x in sys.argv[2:]])
