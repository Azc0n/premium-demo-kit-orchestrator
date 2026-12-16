"""Two account-side choices, two actual payments and the native simulator message flow."""
from export import P, read, cv, np, mix, smooth, engine
from functools import lru_cache
from pathlib import Path
import os, sys, math
from rlottie_python import LottieAnimation

HERE=Path(__file__).resolve().parent
SECTIONS=[(0,59,'S'),(60,90,'left'),(91,179,'C'),(180,210,'right'),
          (211,389,'S'),(390,419,'left'),(420,959,'C'),(960,988,'right')]

class Cube:
    kind='video'
    r_frame_rate='60/1'
    width=1206
    height=2622
    tags_note='two native 3x simulator views'
    count=990
    def __init__(self,e):
        self.faces={}
        e.taps={'screen_width_pt':402,'taps':[]}
        for key in ('S','C'):
            src=e.d/key/'source'
            self.faces[key]=engine.VideoSource(str(src/'take.mp4'))
            for t in read(src/'taps.json')['taps']:
                n=round(t['t']*60)
                t['t']=(n+{28:1,239:2,584:2,674:2,825:2}.get(n,0))/60
                e.taps['taps'].append(t)
        e.path=Path(self.faces['S'].path)
        self.holds=set(read(e.d/'C/board.json')['jitters'])
    @lru_cache(10)
    def still(self,face,n):
        return self.faces[face].frame((0,0,1206,1809),n)
    def frame(self,crop,n):
        if not n or n>=989:return self.still('S',0).copy()
        return self.still('C',n).copy()
    def frames(self,crop,start,count):
        assert not start and count==989
        for index,(a,b,key) in enumerate(SECTIONS):
            if key in self.faces:
                for i,f in enumerate(self.faces[key].frames(crop,a,b-a+1),a):
                    if key=='S' and 27<=i<40:
                        f=mix(self.still(key,26),self.still(key,41),smooth((i-26)/11))
                    elif key=='S' and 241<=i<265:
                        before=self.still(key,238)
                        after=self.still(key,268)
                        t=smooth((i-240)/10.)
                        f=mix(before,after,t)
                        y=1105
                        u=smooth((i-242)/19.)
                        dy=round(75*(1.-u))
                        f[y:]=mix(before[y:],after[y-dy:len(after)-dy],u)
                    if key=='S' and 24<i<41:
                        # The check changes in a single refresh and the control
                        # has no other pressed state. Use a light wash in the
                        # pressed cell while the native check changes.
                        hit=f[582:741,49:1157]
                        q=0.044*smooth((i-24)/7)*smooth((41-i)/10)
                        hit[:]=np.rint(hit*(1.-q)).astype('u1')
                    if key=='C' and i in self.holds or key=='S' and i==305:
                        from motion import between
                        f=between(self.still(key,i-1),self.still(key,i+1))
                    yield f
            else:
                prev=SECTIONS[index-1]
                nxt=SECTIONS[index+1] if index+1<len(SECTIONS) else SECTIONS[0]
                first=self.still(prev[2],prev[1])
                last=self.still(nxt[2],nxt[0])
                for i in range(a,b+1):
                    q=engine.ease_cubic_bezier(.42,0.,.58,1.,(i-a+1)/(b-a+2))
                    out=engine.cube_frame(first,last,q,key)
                    yield out.copy()if not out.flags.writeable else out

def setup(e):
    e.timeline=Cube(e);e.region='top';e.n=990;e.ios=True
    e.metadata.update(timeline=SECTIONS,emoji='APPLE EMOJI Star 28',payment_fx=[686,837])
    # Reuse the hand-matched movement of the input hint. Replace its emoji and
    # all flight artwork with the supplied Apple Emoji TGS at the gold pose.
    os.environ['PW']=str(P.parent)
    sys.path.append(str(P/'review5-ios/post'))
    import paid
    paid.sprite=hint_star
    e.price=paid.price

@lru_cache(1)
def artwork():
    raw=LottieAnimation.from_tgs(str(HERE/'assets/star.tgs'))
    a=np.asarray(raw.render_pillow_frame(frame_num=28,width=320,height=320)).astype('f')
    # rlottie packs its bitmap in premultiplied RGBA.
    return a

def star(dst,x,y,size,rot,opacity,sheen=.0):
    if size<.9 or opacity<.001:return
    plate=artwork()
    s=dst.shape[1]/402
    x*=s;y*=s;size*=s
    margin=int(size*.72+2)
    l=max(0,int(x)-margin);r=min(dst.shape[1],int(x)+margin+1)
    t=max(0,int(y)-margin);b=min(dst.shape[0],int(y)+margin+1)
    if l>=r or t>=b:return
    d=plate.shape[0]
    transform=cv.getRotationMatrix2D(((d-1)*.5,(d-1)*.5),rot,size/d)
    transform[:,2]+=(x-l-(d-1)*.5,y-t-(d-1)*.5)
    sample=cv.warpAffine(plate,transform,(r-l,b-t),flags=cv.INTER_LINEAR)
    alpha=sample[...,3:]*opacity/255.
    area=dst[t:b,l:r].astype('f')
    # Soft contact shadow from the same coverage mask. No second star outline.
    if size>35:
        shadow=cv.GaussianBlur(alpha[...,0],(19,19),4.5)
        shadow=np.roll(shadow,4,axis=0)
        area*=1.-shadow[...,None]*.123
    rgb=sample[...,:3]*opacity
    if .001<sheen<.999:
        a=np.arange(l,r,dtype='f')[None,:]+.38*(np.arange(t,b,dtype='f')[:,None]-y)
        shine=np.exp(-((a-x+(0.72-sheen*1.44)*size)/(.090*size))**2)
        rgb+=(255.*alpha-rgb)*shine[...,None]*.53
    dst[t:b,l:r]=np.clip(.5+area*(1.-alpha)+rgb,0,255).astype('u1')

def hint_star(f,x,y,diam,frame=0,turn=0,gain=1.,which=1):
    if which==1:star(f,x,y,diam*1.12,turn,gain)
    if which==3:
        for j,angle in enumerate((0.,2.,4.25)):
            age=(frame-4*j)/56.
            if 0<age<1:
                a=angle+age*.61
                r=18+age*35
                strength=math.sin(age*math.pi)**.7
                star(f,x+r*math.cos(a),y+.59*r*math.sin(a),22*strength,-10+age*53,gain*strength)

# Cubic arcs converge on the current client's avatar, inside its glass rim.
ARCS=[(-9,64,361,332,286,206,57,24),
      (-1,71,295,398,254,203,68,-18),
      (3,70,371,373,370,178,53,17),
      (-4,77,185,486,126,181,68,-22),
      (8,65,266,502,215,258,55,30)]
def flights(f,n):
    for delay,span,ax,ay,bx,by,diameter,spin in ARCS:
        t=(n-delay)/span
        if t<=0 or t>=1:continue
        x,y=350.,574.
        # Ease along each continuous path, including the terminal approach.
        u=.48*t+.52*smooth(t)
        a=1.-u
        x=a**3*x+3*a*a*u*ax+3*a*u*u*bx+u**3*364
        y=a**3*y+3*a*a*u*ay+3*a*u*u*by+u**3*86
        appear=smooth(t/.15)
        vanish=smooth((1.-t)/.17)
        size=diameter*(.15+.85*appear)*(.31+.69*vanish)
        size*=1.+.12*math.sin(smooth((t-.12)/.31)*math.pi)
        star(f,x,y,size,spin*math.sin(math.pi*(t*1.6-.2)),appear*vanish,smooth((t-.11)/.74))
    t=(n-49)/75
    if 0<t<1:
        amount=smooth(t/.26)*smooth((1.-t)/.35)
        for i in range(5):
            angle=2*math.pi*i/5-.5*math.pi+.44*t
            rad=22+10*smooth(t/.72)
            k=amount*smooth((t-.02*i)/.14)
            star(f,364+math.cos(angle)*rad,86+math.sin(angle)*rad,19*k,35*t+i*6,k,t)

def polish(e,i,f):
    if 427<i<523:
        # Centre the spring extremum on one display tick. The symmetric
        # two-frame minimum would otherwise stall the small hint text.
        phase=i+.5*smooth((i-501)/8.)*smooth((521-i)/8.)
        return e.price(e,phase,f)
    if 630<=i<=645:
        # The native check animates independently. Keep that exact layer
        # over the same still glass card while the title remains anchored.
        tick=np.s_[950:1036,380:460]
        plate=e.still(628).copy()
        plate[tick]=f[tick]
        return plate
    if 590<i<604 or 679<i<692:
        from glass import payment
        f=payment(e,i,f)
    if 831<i<844:
        from glass import paid_toast
        f=paid_toast(e,i,f)
    if 708<=i<=714 or 802<=i<=806:
        from travel import payment
        f=payment(i,f)
    for start in (695,846):
        if start-10<=i<min(960,start+129):
            flights(f,i-start)
    return f
