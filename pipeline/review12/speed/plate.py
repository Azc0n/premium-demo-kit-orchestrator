"""Preserve the native arrow and ring; finish the two counters as one plate."""
import numpy as np
from wheel import phase, ease, align
from motion import Counter

def coverage(xx,yy,left,top,right,bottom,r):
    dx=np.maximum(np.maximum(left+r-xx, xx-right+r),0.)
    dy=np.maximum(np.maximum(top+r-yy, yy-bottom+r),0.)
    return ease((r+.95-np.hypot(dx,dy))/1.9)

def blend(dst,src,amount):
    if isinstance(amount,np.ndarray):amount=amount[...,None]
    dst[:]=dst+(src-dst)*amount

class Plate:
    def __init__(self,font,get):
        self.font=font
        self.ios=font.ios
        self.counter=Counter(font,'vid')
        # The original stops animating its icon as the total is reached.
        # Keep that exact terminal shape and scale it back on its own axis.
        if self.ios:
            raw=get('vid',482)
            self.icon=np.clip((raw[73:165,43:135,1].astype('f')-28)/224.,0.,1.)
        else:
            raw=get('vid',479)
            self.icon=np.clip((raw[29:83,32:86,1].astype('f')-1)/254.,0.,1.)
            # The captured last sample is still 18 degrees short. Reuse
            # the same radius and antialiasing from the opposite arc.
            arc=self.icon[:,::-1].copy()
            self.icon[21:47,44:]=arc[21:47,44:]
        self.icon[self.icon<.055]=0.
        self.end=482 if self.ios else 479
        self.h,self.w=(205,543) if self.ios else (115,351)
        self.y,self.x=np.ogrid[:self.h,:self.w]
        self.y=self.y.astype('f')+.5
        self.x=self.x.astype('f')+.5

    def zoom(self,i):
        # Measured from the native timer and the top edge of the movie.
        if self.ios:
            t=(0.,.113,.216,.345,.476,.609,.689,.747,.842,.904,.948,.974,.993,1.)
            if i<=465:return t[max(0,min(i-306,len(t)-1))]
            return 1.-phase(i,465,482)
        t=(0.,.13,.285,.395,.501,.566,.67,.739,.85,.93,.97,1.)
        if i<=479:return t[max(0,min(i-306,len(t)-1))]
        return 1.-phase(i,479,494)

    def clock(self,mask,i,x,y,z,move):
        # Carry the unchanged prefix across the collapse with the icon.
        dy=1.4 if self.ios else .4
        if self.ios:pref,last,mute=27.5,68.-1.6*move,119.
        else:pref,last,mute=16.,41.-2.*move,70.
        self.font.place(mask,'prefix',x+pref*z,y,z)
        gate=ease((.77*self.font.cap*z-np.abs(self.y[:,0]-y))/(.22*self.font.cap*z))
        for j,boundary in enumerate(([370,430,490] if self.ios else [366,426,486])):
            if i>=boundary+5:continue
            p=phase(i,boundary-5,boundary+5)
            for val,u in [(4-j,p),(3-j,p-1.)]:
                self.font.place(mask,'t'+str(val),x+last*z,y+u*self.font.cap*z*1.14,
                                z,1.-abs(u)**2.04,gate)
            break
        else:self.font.place(mask,'t1',x+last*z,y,z)
        amount=phase(i,306,314) if self.ios else phase(i,478,486)
        self.font.place(mask,'mute',x+mute*z,y+dy*z,z,amount)

    def __call__(self,f,i):
        if not 302<=i<499:return
        left,top=(25,1040) if self.ios else (8,700)
        target=f[top:top+self.h,left:left+self.w]
        panel=target.astype('f')
        z=self.zoom(i)
        k=i-self.end
        move=phase(k,3,13)
        collapse=phase(k,4,13)
        fade=1.-phase(k,0,5)
        unroll=phase(i,303 if self.ios else 302,309.8 if self.ios else 308.3)
        slim=phase(i,369,378)
        if self.ios:
            factor=(33.+3.75*z)/36.75
            tx=153.+19.*z
            clock_y=99.+7.*z
            size_y=138.+11.*z
            l=26.+5.5*z
            t=62.+3.*z
            h=114.+13.*z
            # Width follows the zoom as well as the fourth digit.
            r=(287.+32.*z)*(1.-unroll)+(479.+48.*z-29.*slim)*unroll
            r=r*(1.-collapse)+194.*collapse
            h=h*(1.-collapse)+54.*collapse
            rad=(27.+3.*z)*(1.-collapse)+27.*collapse
            active_clock_x=tx*(1.-move)+47.5*move
            clock_y=clock_y*(1.-move)+88.*move
            ix,iy=89.,119.
            fill=(27.8+(self.x/510.)**2.7*(5.+6.*ease((self.y-73.)/120.)))
            tint=np.stack([fill+.012*np.maximum(self.x-235.,0),fill,fill],axis=2)
        else:
            factor=(23.+1.55*z)/24.55
            tx=94.5+5.5*z
            clock_y=54.5-13.5*z
            size_y=82.5-12.*z
            l=22.+1.5*z
            t=37.-14.5*z
            h=62.+4.5*z
            r=(192.+9.*z)*(1.-unroll)+(316.+15.*z-17.*slim)*unroll
            r=r*(1.-collapse)+124.*collapse
            h=h*(1.-collapse)+33.*collapse
            rad=15.+z
            active_clock_x=tx*(1.-move)+36.5*move
            clock_y=clock_y*(1.-move)+(53.5-13.5*z)*move
            ix,iy=59.-3.*(1.-z),56.+13.*(1.-z)
            fill=.8+(self.x/316.)**2.7*(2.+10.*ease((self.y-27.)/68.))
            tint=np.stack([fill*1.03,fill,fill],axis=2)
        shape=coverage(self.x,self.y,l,t,r,t+h,rad)
        if k>0:
            # The simulator reflows text before its background has resized.
            # Clear just the retiring labels inside the dark video corner.
            if self.ios:
                strip=((self.x>40)&(self.x<405)&(self.y>70)&(self.y<165))
                dirt=strip&(panel[:,:,1]>23.)
                black=2.+(self.x/397.)**2.2*(6.+18.*ease((self.y-67.)/103.))
                field=np.stack([black*1.15,black,black*.9],axis=2)
                blend(panel,field,dirt.astype('f'))
                # The old shape has a square corner for eleven refreshes.
                old=(self.x>=26)&(self.x<195)&(self.y>61)&(self.y<117)
                blend(panel,field,((old&(shape<1.)&(panel[:,:,1]>17))).astype('f'))
            else:
                strip=((self.x>28)&(self.x<195)&(self.y>t+1.)&(self.y<98))
                dirt=strip&(panel[:,:,1]>15.)
                black=1.+(self.x/200.)**2.5*(5.+3.*ease((self.y-45.)/52.))
                field=np.stack([black,black,black],axis=2)
                blend(panel,field,dirt.astype('f'))
            blend(panel,tint,shape)
        else:
            blend(panel,tint,shape*ease((self.x-tx+11.)/6.))
        ink=np.zeros((self.h,self.w),'f')
        if k>0 and fade>0.:
            scale=(1.-phase(k,0,6)*.36)*(1. if self.ios else factor)
            delta=.5*len(self.icon)*scale
            ink[:]=align(self.icon,ix-delta,iy-delta,self.w,self.h,scale)*fade
        self.clock(ink,i,active_clock_x,clock_y,factor,move)
        if fade>0.:
            # Horizontal contraction starts after the last reading has
            # landed. Keep it separate from the upper timer while fading.
            self.counter.put(ink,i,tx,size_y-2.*collapse,factor,fade)
            ink*=ease((r-self.x-6.)/8.)
            if not self.ios and -5<=k<=0:
                arc=self.icon[21:47,44:]
                arc=arc*ease((self.y[50:76]-73.+(k+5)*3.)/3.)
                np.maximum(ink[50:76,76:86],arc,out=ink[50:76,76:86])
        blend(panel,252. if self.ios else 255.,np.clip(ink,0.,1.))
        strength=phase(i,301,304)*(1.-phase(i,495,499))
        blend(panel,target,1.-strength)
        target[:]=np.rint(panel).clip(0,255)
