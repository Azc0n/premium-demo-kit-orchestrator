"""Preserve the app's four native silhouettes as endpoints of the SceneKit motion."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'pipeline/review9/studio'))
import grade,android8,badge,flight8
from common import RAW,cv,np,soft,engine

def artwork(shot,position):
    """Isolate a premultiplied, antialiased application glyph from flat glass."""
    x,y,h=position
    s=shot.shape[1]/780.
    left,top=round((x-18)*s),round((y-18)*s)
    r=round(36*s)
    px=shot[top:top+r,left:left+r].astype('f')
    t=np.linspace(0,1,r,dtype='f')[:,None,None]
    paper=(1.-t)*np.median(px[:2],axis=0)+t*np.median(px[-2:],axis=0)
    px=px.astype('f')
    # The blue channel is an excellent discriminator against black text
    # and holds the residual subpixel coverage around the printed star.
    depth=paper-px
    strength=(px[:,:,2]-px[:,:,:2].min(2))
    core=(strength>75)&(px[:,:,2]>160)
    core=cv.erode(core.astype('u1'),np.ones((3,3),'u1')).astype(bool)
    ink=np.median(px[core],axis=0)
    v=paper-ink
    alpha=np.clip((depth*v).sum(2)/np.maximum(1.,(v*v).sum(2)),0,1)
    alpha*=soft((strength-1.)/18.)
    alpha*=soft((px[:,:,2]-131.)/35.)
    alpha[alpha<.018]=0.
    a=alpha[:,:,None]
    rgb=np.clip(px-paper*(1.-a),0,255*a)
    sprite=np.dstack((rgb,a)).astype('f')
    return sprite,x*s-left-.5,y*s-top-.5,ink

class Join:
    def __init__(self,platform,src,geo,actor):
        self.art=[]
        for i,idx in enumerate((0,110 if platform=='iOS' else 154)):
            pos=actor.row if i else actor.header
            self.art.append(artwork(src.frame(geo.crop,idx),pos))

    def __call__(self,frame,dest,way,n,header,row):
        # Frame coordinates refer to pixel centres. The renderer uses the
        # measured physical badge size on this platform at both endpoints.
        begin,end=(row,header) if way else (header,row)
        scale=frame.shape[1]/780.
        cx,cy,height=json.loads((dest/'box.json').read_text())
        def pose(d):
            spec,p,q,lift=flight8.motion(way,n+d)
            x=(begin[0]*(1-q)+end[0]*q+(25 if way else -24)*lift)*scale-.5
            y=(begin[1]*(1-p)+end[1]*p)*scale-.5
            size=((1-p)*begin[2]+p*end[2]+(243 if way else 286)*lift)*scale
            return x,y,size,lift
        x,y,size,lift=pose(0)
        rad=size*.87+16*scale
        l,t=max(0,int(x-rad)),max(0,int(y-rad))
        r,b=min(frame.shape[1],int(x+rad+1)),min(frame.shape[0],int(y+rad+1))
        plate=frame[t:b,l:r]
        composite=np.zeros((*plate.shape[:2],4),'f')
        # Keep lighting and outline independent. Lose the last specular
        # highlight first, then register the edge while it is face-on.
        leaving=n<12
        endpoint=way if leaving else 1-way
        source,u,v,tint=self.art[endpoint]
        flat=1.-soft(n/5.5) if leaving else soft((n-(35 if way else 34))/(13. if way else 17.))
        tone=1.-soft(n/8.) if leaving else soft((n-(28 if way else 30))/(16. if way else 17.))
        def place(img,factor,ox,oy,x,y):
            m=np.float32([[factor,0,x-l-factor*ox],[0,factor,y-t-factor*oy]])
            return cv.warpAffine(img,m,(r-l,b-t),flags=cv.INTER_CUBIC)
        for j,(d,weight) in enumerate(flight8.SAMPLES):
            px,py,side,up=pose(d)
            if flat<1:
                img=cv.imread(str(dest/f'{way}_{n}_{j}.png'),-1)
                mom=cv.moments(img[:,:,3])
                ox=cx-.5+.54*up*(mom['m10']/mom['m00']-cx+.5)
                oy=cy-.5+.47*up*(mom['m01']/mom['m00']-cy+.5)
                k=side/height
                resolution=max(32,round(832*k*1.52))
                rgb=cv.cvtColor(img,cv.COLOR_BGRA2RGBA).astype('f')
                rgb[:,:,3:]/=255.
                rgb[:,:,:3]*=rgb[:,:,3:]
                reduced=cv.resize(rgb,(resolution,resolution),interpolation=cv.INTER_AREA)
                shot=place(reduced,832.*k/resolution,(ox+.5)*resolution/832.-.5,
                           (oy+.5)*resolution/832.-.5,px,py)
                if tone>0:
                    shot[:,:,:3]+=(shot[:,:,3:]*tint-shot[:,:,:3])*tone
                composite+=shot*(weight*(1-flat))
            if flat>0:
                flat_pose=place(source,side/(scale*(header,row)[endpoint][2]),u,v,px,py)
                composite+=flat_pose*(weight*flat)
        alpha=np.clip(composite[:,:,3:],0,1)
        if lift>.015:
            small=cv.resize(alpha,(max(1,(r-l)//5),max(1,(b-t)//5)),interpolation=cv.INTER_AREA)
            contact=cv.GaussianBlur(small,(0,0),3.4*scale)
            shadow=cv.resize(contact,(r-l,b-t))
            shadow=np.roll(shadow,round(7*scale),0)
            plate[:]=np.rint(plate*(1-shadow[:,:,None]*lift*np.float32([.12,.15,.06])))
        plate[:]=np.rint(np.clip((1.-alpha)*plate+composite[:,:,:3],0,255))

class Unified:
    def __call__(self,src,geo,i,f):
        if i==0:
            if self.ios:
                self.header=(501.89,153.18,26.8)
                self.row=(401.64,642.63,27.4)
            else:
                self.header=(452.5,137.,24.)
                self.row=(367.5,706.5,23.)
            self.render=Join('iOS' if self.ios else 'Android',src,geo,self)
        old=badge.paint
        badge.paint=self.render
        try:return super().__call__(src,geo,i,f)
        finally:badge.paint=old
class Apple(Unified,badge.Flight):
    # The glass title has already landed before the message list settles.
    # Measuring the page edge as its motion gave the name a 1 px step back
    # at frame 200. Use the actual motion of the static first row instead.
    displacement=(12.94,11.60,9.96,8.75,7.45,5.75,4.08,2.58,1.94,1.29,.65,.32,0.,0.,-.26,-.65,0.)
    def ios_frame(self,src,geo,i,f,j,n):
        if not j or i<173:return super().ios_frame(src,geo,i,f,j,n)
        if i==173:
            path=np.float32(self.displacement)
            padded=np.pad(path,(0,6))
            trend=cv.GaussianBlur(padded[None,:],(9,1),1.62)[0][:len(path)]
            trend[-4:]=[.03,.01,0.,0.]
            weight=soft((np.arange(len(path))-.25)/4.)
            self.delta[184:201]+=weight*(trend-path-self.delta[184:201])
        original=badge.slide
        def slide(img,dx,edge,y0,factor):
            # The first and last rows of the title are in the glass layer.
            # Only the cells below it complete the remaining few pixels.
            amount=soft((i-173)/8.)
            shifted=original(img,dx,edge,y0,factor)
            if shifted is img:return img
            h=round(272.*img.shape[1]/780.)
            y=np.arange(h).astype('f')[:,None]*780./img.shape[1]
            fade=amount*(1.-soft((y-212.)/60.))
            shifted[:h]=np.rint(shifted[:h]+(img[:h].astype('f')-shifted[:h])*fade[:,:,None])
            return shifted
        badge.slide=slide
        try:return super().ios_frame(src,geo,i,f,j,n)
        finally:badge.slide=original

class Droid(Unified,android8.AndroidFlight):pass

if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    if dest.name=='iOS':
        p=root/'.local/create11/badge/profile_badge'
        p.mkdir(parents=True,exist_ok=True)
        for rel in ['source','script.json','current-taps.json','slots.json']:
            if not (p/rel).exists():(p/rel).symlink_to(RAW/'iOS/profile_badge'/rel)
        edit=grade.Grade(p,dest)
        edit.flight=Apple('iOS',RAW/'star')
        edit.finish()
    elif dest.name=='Android':
        android8.AndroidFlight=Droid
        android8.export('profile_badge',RAW,dest)
    else:raise ValueError('Expected iOS or Android destination')
