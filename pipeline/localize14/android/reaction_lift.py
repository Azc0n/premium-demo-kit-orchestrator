"""Carry the selected Robo Emoji from the native picker to the recorded reaction chip."""
import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation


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


def clear_camera(frame, top):
    pane = frame[62:649, 36:624].copy()
    frame[:110] = top
    frame[110:697, 36:624] = pane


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
        e.prefetch([482,625,*range(801,844)])
        self.chip=None
        self.arrival=None
        for i in range(801,842):
            f=e.still(i)
            if self.chip is None:
                r,g,b=cv.split(f[515:775,349:483])
                sky=(b>219)&(r<114)&(g>115)
                bounds=cv.connectedComponentsWithStats(np.uint8(sky))[2][1:]
                boxes=[(int(x)+349,int(y)+515,int(w),int(h)) for x,y,w,h,n in bounds
                       if 79<=w<=110 and 36<=h<=52 and n>2600]
                if len(boxes)==1:
                    self.chip=boxes[0],i
            pose=flight_pose(f)
            if pose and self.chip is not None:
                self.arrival=i
                self.tx,self.ty,self.tw,self.th=pose
                break
        if self.arrival is None:
            raise ValueError(('Missing native robot landing',e.code,self.chip))
        # Registration uses the original face panel. Do not anchor to the
        # center of the .tgs canvas, which shifts as the body turns.
        self.final=self.match(e.still(self.arrival))
        self.initial=0
        self.rear=e.still(482).copy()
        (x,y,w,h),self.chip_tick=self.chip
        region=np.s_[y-5:y+h+5,x-5:x+w+5]
        stable=e.still(self.chip_tick)
        self.rear[region]=stable[region]
        self.rear[:,:320]=stable[:,:320]
        self.rear[y-4:]=stable[y-4:]
        self.top=e.still(625)[:110].copy()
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
        for tick in range(9,37):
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

    def draw(self,i,frame):
        if i<710:
            clear_camera(frame,self.top)
            return frame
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
            clear_camera(frame,self.top)
            if i==788:
                self.picker=frame.copy()
        elif i<=797:
            a=smooth((i-789)/8.)
            frame=cv.addWeighted(self.picker,1.-a,self.rear,a,0.)
        elif i<=self.chip_tick:
            frame=self.rear.copy()
        else:
            # Use the localized pane before the robot came into view to
            # cover only its fading duplicate. Other chips keep animating.
            (_,y,_,_),_=self.chip
            frame[185:y-4,324:709]=self.rear[185:y-4,324:709]
        if i<720:
            return frame
        if i<=789:
            t=(i-719)/70.
            growth=smooth(t)
            self.paint(frame,i-720,575.+growth,349.-72.*growth,(64.+161.*growth)/260.)
        else:
            # Match speed and size at the first bright AVD exposure. The
            # flight ends on that exact tick, with no extra held frames.
            t=(i-789)/(self.arrival-789)
            _,tick,scale=self.final
            px=576.+(self.tx-576.)*(t*t*(1.45-.45*t))
            py=277.+(self.ty-277.)*(t*t*(1.5-.5*t))
            self.paint(frame,round(69+(tick-69)*t),px,py,225./260.+(scale-225./260.)*smooth(t))
        return frame


def draw(e,i,f):
    if not hasattr(e,'reaction_lift'):
        e.reaction_lift=Lift(e)
    return e.reaction_lift.draw(i,f)
