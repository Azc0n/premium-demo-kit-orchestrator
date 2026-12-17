"""Carry the selected Robo Emoji from the native picker to the recorded reaction chip."""
import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation

from reaction_pane import lower


def smooth(u):
    u = min(1., max(0., u))
    return u*u*(3.-2.*u)


def robot_face(frame):
    """Find the robot's dark display, independent of the moving eyes and tongue."""
    r, g, b = cv.split(frame[:, :, :3].astype('i2'))
    screen = (g < 107) & (r < 145) & (b < 161) & (b > r+6) & (b > g+5)
    boxes = cv.connectedComponentsWithStats(np.uint8(screen))[2][1:]
    return max(((int(n), int(x)+w*.5, int(y)+h*.5, int(w), int(h))
                for x, y, w, h, n in boxes if n > 35 and .75*h < w < 1.55*h
                and n > .29*w*h), default=(0,)*5)


def loaded_sheet(e):
    """The neighboring Mad Emoji tiles must be loaded before the grid moves.

    The two rows of Robo Emoji are present before the rows below them.
    Walk the local video up to the moment the selected tile clears.
    """
    if hasattr(e,'robot_sheet'):
        return e.robot_sheet
    e.prefetch(range(704,728))
    viable=[]
    for i in range(704,728):
        f=e.still(i)
        region=f[357:576,42:618].astype('i2')
        count=np.sum((region[:,:,0]-region[:,:,2]>90)&(region[:,:,0]>177))
        tile=f[265:333,539:612,1]
        # Image receivers fade the entire neighboring pack in over several
        # ticks. A count of yellow pixels alone can accept a half-clear row.
        mad=cv.cvtColor(f[376:602,42:618],cv.COLOR_RGB2HSV)[:,:,1]
        if count>22500 and (mad>180).sum()>23500 and (tile<103).sum()>800:
            viable.append(i)
    if not viable:
        raise ValueError(('No complete Robo Emoji section before lift',e.code))
    e.robot_sheet=viable
    return viable


class Duck:
    """Keep the selected duck opaque until the chat decoder catches up."""
    def __init__(self, e):
        self.e = e
        self.art = LottieAnimation.from_tgs(str(e.path/'assets/packsnight/DuckEmoji/04-duck.tgs'))
        # Takes differ by more than thirty ticks between the press and
        # the first usable pose. Do not use that delay as flight time.
        self.ready = None
        for tick in range(349, 387):
            pose = e.still(tick)
            r, g, b = cv.split(pose[468:557, 114:195])
            ys, xs = np.where((r>200) & (g>94) & (b<95))
            if len(xs)>420 and np.median(ys)>58:
                # This exposure is the rest behind the whole flight. The
                # pale disc of the burst must not be frozen into it.
                r, g, b = cv.split(pose[470:592, 96:236].astype('i2'))
                if np.count_nonzero((r>238) & (g>200) & (g<246) & (b<g-4)) > 1500:
                    break
                self.ready = tick
                self.rear = pose[:649].copy()
                self.seat = pose[497:556,137:192].copy()
                if tick >= 355:
                    break
        if self.ready is None:
            raise ValueError(('retake, no seated Duck Emoji before the burst',e.code))
        self.span = min(16, self.ready-336)
        # Restore the chip's blue seat only. The localized count, its
        # antialiased border and the message all come from this exposure.
        strip = np.median(self.rear[497:556, 192:195], axis=1, keepdims=True)
        x,y = np.meshgrid(np.arange(144,192),np.arange(497,556))
        inside = (x>=157) | (np.hypot(x-157.,y-528.)<24.)
        seat = self.rear[497:556, 144:192]
        seat[:] = np.where(inside[...,None],strip,seat)
        print('DUCK_LIFT',e.code,self.ready,flush=True)

    def frame(self, i, f):
        if i < 336:
            lower(self.e,i,f)
            if i == 335:
                self.menu=f[:697].copy()
                spot=self.menu[244:313,260:329]
                spot[:]=np.median(spot[:2],axis=0)
            return f
        if i >= self.ready:
            return f
        # The rocket below the pane continues to play in the simulator.
        # Keep it live while dismissing the menu independently of the duck.
        f[:649]=self.rear
        if i<348:
            a=smooth((i-338)/10.)
            cv.addWeighted(self.menu,1.-a,f[:697],a,0.,f[:697])
        t=min(1.,(i-336)/self.span)
        p=smooth(t)
        x=294.+(166.-294.)*p-20.*np.sin(np.pi*p)
        y=278.+(528.-278.)*p
        side=64.-12.*p+14.*np.sin(np.pi*p)
        art=np.asarray(self.art.render_pillow_frame(i-336,width=128,height=128))
        a=art[:,:,3:].astype('f')/255.
        scale=side/128.
        lo, top=round(x)-45,round(y)-45
        transform=np.float32([[scale,0.,x-lo-.5*side],[0.,scale,y-top-.5*side]])
        layer=cv.warpAffine(np.dstack((art[:,:,:3]*a,a)),transform,(90,90),flags=cv.INTER_CUBIC)
        dest=f[top:top+90,lo:lo+90]
        dest[:]=np.uint8(np.clip(.5+layer[:,:,:3]+dest*(1.-layer[:,:,3:]),0.,255.))
        fade=min(6,self.ready-336-self.span)
        if i > self.ready-fade:
            blend=smooth((i-self.ready+fade)/fade)
            seat=f[497:556,137:192]
            cv.addWeighted(seat,1.-blend,self.seat,blend,0.,seat)
        return f


def duck(e,i,f):
    if not hasattr(e,'duck_lift'):
        e.duck_lift=Duck(e)
    return e.duck_lift.frame(i,f)


def flight_pose(frame):
    """First fully opaque native emoji on the way to the reaction count."""
    n,x,y,w,h=robot_face(frame[220:764,300:703])
    if n<7400 or w<95 or h<82:
        return None
    x,y=x+300,y+220
    if x<391 or x>510 or y<383:
        return None
    face=frame[int(y)-19:int(y)+19,int(x)-29:int(x)+29,1]
    if np.percentile(face,32)>79:
        return None
    return x,y,w,h


class Lift:
    """Follow a single original TGS between its two native Android views.

    The AVD's regular preview and its chat reaction are separately decoded
    and sometimes entirely transparent for several video frames. Only the
    transient robot uses the pack TGS. All text, counters, chips, and the
    flying particles after the handoff remain native to this recording.
    """
    def __init__(self,e):
        self.e=e
        self.art=LottieAnimation.from_tgs(str(e.path/'assets/picker/RoboEmoji/16_🤖.tgs'))
        self.mattes={}
        self.sheet=loaded_sheet(e)
        e.prefetch([482,625,*range(797,844)])
        self.chip=None
        self.arrival=None
        # A quick take lands a few ticks after the picker has faded.
        for i in range(797,866):
            f=e.still(i)
            if self.chip is None:
                r,g,b=cv.split(f[515:775,349:483])
                sky=(b>219)&(r<114)&(g>115)
                bounds=cv.connectedComponentsWithStats(np.uint8(sky))[2][1:]
                boxes=[(int(x)+349,int(y)+515,int(w),int(h)) for x,y,w,h,n in bounds
                       if 79<=w<=110 and 36<=h<=52 and n>2600]
                if len(boxes)==1:
                    self.chip=boxes[0],i
            # A fully decoded robot can still be halfway across the
            # message. Wait for the native copy to actually reach the chip.
            n,u,v,w,h=robot_face(f[260:765,260:701])
            if (self.chip is not None and n>4200 and 389<=u+260<=403 and
                    v+260>self.chip[0][1]-20 and w>85 and h>75):
                self.arrival=i
                self.tx,self.ty,self.tw,self.th=pose=(u+260,v+260,w,h)
                break
        if self.arrival is None:
            raise ValueError(('Missing native robot landing',e.code,self.chip))
        # Registration uses the original face panel. Do not anchor to the
        # center of the .tgs canvas, which shifts as the body turns.
        self.final=self.match(e.still(self.arrival))
        self.rear=e.still(482).copy()
        (x,y,w,h),self.chip_tick=self.chip
        self.target=y+h*.5-9.
        region=np.s_[y-5:y+h+5,x-5:x+w+5]
        stable=e.still(self.chip_tick)
        self.rear[region]=stable[region]
        self.rear[:,:320]=stable[:,:320]
        self.rear[y-4:]=stable[y-4:]
        print('ROBO_LIFT',e.code,self.sheet,self.arrival,pose,self.final,self.chip,flush=True)

    def sprite(self,tick):
        if tick not in self.mattes:
            a=np.asarray(self.art.render_pillow_frame(tick,width=260,height=260))
            _,x,y,w,h=robot_face(np.where(a[:,:,3:]>=128,a[:,:,:3],255))
            if w<90 or h<88:
                raise ValueError(('Missing display in robot TGS',tick))
            alpha=a[:,:,3:].astype('f')/255.
            self.mattes[tick]=np.dstack((a[:,:,:3]*alpha,alpha)),(x,y,w,h)
        return self.mattes[tick]

    def match(self,frame):
        region=frame[int(self.ty)-105:int(self.ty)+105,int(self.tx)-120:int(self.tx)+120]
        best=None
        for tick in range(0,52):
            img,(x,y,w,h)=self.sprite(tick)
            scale=(self.tw+self.th)/(w+h)
            transform=np.float32([[scale,0.,120-x*scale],[0.,scale,105-y*scale]])
            target=cv.warpAffine(img,transform,(240,210))
            error=np.minimum(80.,np.abs(target[:,:,:3]-region).max(2))
            score=cv.mean(error,np.uint8(target[:,:,3]>.94))[0]
            if best is None or score<best[0]:
                best=score,tick,scale
        return best

    def paint(self,frame,tick,cx,cy,scale):
        img,(x,y,_,_)=self.sprite(tick)
        left,top=round(cx-scale*x)-2,round(cy-scale*y)-2
        side=int(np.ceil(260*scale))+5
        transform=np.float32([[scale,0.,cx-scale*x-left],[0.,scale,cy-scale*y-top]])
        layer=cv.warpAffine(img,transform,(side,side),flags=cv.INTER_CUBIC)
        target=frame[top:top+side,left:left+side]
        target[:]=np.uint8(np.clip(.5+layer[:,:,:3]+target*(1.-layer[:,:,3:]),0.,255.))

    def restore(self,frame,box):
        # Register the clean plate to the message itself. During the
        # second count insertion RecyclerView moves the entire row.
        z=int(self.target)-220
        stamp=self.rear[z:z+166,121:252,1]
        scores=cv.matchTemplate(frame[z-44:z+210,121:252,1],stamp,cv.TM_CCOEFF_NORMED).ravel()
        pos=int(scores.argmax())
        shift=pos-44.
        if 0<pos<len(scores)-1:
            left,mid,right=scores[pos-1:pos+2]
            shift+=float(.5*(right-left)/max(1e-5,2.*mid-left-right))
        n,x,y,w,h=box
        if n<4200 or w<86 or h<74:
            a,b,lo,hi=254,721,185,int(self.target)-20
            weight=None
        else:
            x,y=int(x+259),int(y+252)
            a,b=max(228,x-168),min(735,x+168)
            lo,hi=max(185,y-153),min(int(self.target)+56,y+153)
            yy,xx=np.ogrid[lo:hi,a:b]
            dist=np.hypot(np.maximum(0.,abs(xx-x)-.485*w),np.maximum(0.,abs(yy-y)-.44*h))
            weight=np.clip((.32*w+28.-dist)/28.,0.,1.).astype('f')
        matrix=np.float32([[1.,0.,-a],[0.,1.,shift-lo]])
        donor=cv.warpAffine(self.rear,matrix,(b-a,hi-lo),flags=cv.INTER_CUBIC)
        area=frame[lo:hi,a:b]
        if weight is None:
            area[:]=donor
        else:
            cv.blendLinear(donor,area,weight,1.-weight,area)

    def draw(self,i,frame):
        if i<710:
            return lower(self.e,i,frame)
        if i>=self.arrival:
            return frame
        if i<=788:
            # Reuse the native glass only where the original transient
            # preview would overlap the single foreground robot.
            if i<self.sheet[0]:
                frame[146:644,40:620]=self.e.still(self.sheet[0])[146:644,40:620]
            if i>=720:
                index=(i-720)%max(1,2*(len(self.sheet)-1))
                plate=self.e.still(self.sheet[abs(index-len(self.sheet)+1)])
                # Start and end on gutters, never through another moving tile.
                frame[60:134,363:730]=plate[60:134,363:730]
                frame[134:338,400:730]=plate[134:338,400:730]
                blank=frame[261:337,540:613]
                blank[:]=np.median(frame[258:261,540:613],axis=0)
            lower(self.e,i,frame)
            if i==788:
                self.picker=frame.copy()
        elif i<=797:
            a=smooth((i-789)/8.)
            frame=cv.addWeighted(self.picker,1.-a,self.rear,a,0.)
        elif i<=self.chip_tick:
            frame=self.rear.copy()
        else:
            # Restore just the incoming copy's lane. Once the robot is
            # opaque, follow it with a smaller matte so the native particle
            # burst and neighboring reaction counts stay live.
            self.restore(frame,robot_face(frame[252:777,259:720]))
        if i<720:
            return frame
        if i<=789:
            t=(i-719)/70.
            growth=smooth(t)
            self.paint(frame,(self.final[1]+i-self.arrival)%180,575.+growth,349.-72.*growth,(64.+161.*growth)/260.)
        else:
            # Nineteen ticks for the gesture, independent of the AVD's
            # asynchronous preview. Continue the real TGS on the message
            # until the first matching native display, without reversing.
            end=min(808,self.arrival)
            t=smooth((i-789)/(end-789))
            settle=smooth((i-max(789,self.arrival-12))/min(12,self.arrival-789))
            _,tick,scale=self.final
            px=576.+(397.-576.)*t+16.*np.sin(np.pi*t)+(self.tx-397.)*settle
            py=277.+(self.target-277.)*t+(self.ty-self.target)*settle
            size=225./260.+(1.05-225./260.)*t+(scale-1.05)*settle
            self.paint(frame,(tick+i-self.arrival)%180,px,py,size)
        return frame


def draw(e,i,f):
    if not hasattr(e,'reaction_lift'):
        e.reaction_lift=Lift(e)
    return e.reaction_lift.draw(i,f)
