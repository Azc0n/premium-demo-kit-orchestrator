"""Resume the live chat translation pop over its two-tick initialization."""
import cv2 as cv, numpy as np
def fix(self,i,f):
 if i<511 or i>513:return f
 # f513 and f514 have the real rounded material edge at +4 and +79 device
 # pixels, at the same depth. Retain that edge. Keep both phone controls
 # fixed while the group, including the heart, begins to follow the gesture.
 h,w=f.shape[:2]
 s=w/1206.
 old=self.still(510)
 start=self.still(513)
 lead=self.still(514)
 delta=(2,11,35)[i-511]
 body=old if i==511 else start
 x0=round(s*(0 if i==511 else 4))
 x1=round(s*delta)
 p=round(s*79)
 y=round(s*334)
 d=x1-x0
 out=f.copy()
 out[y:,x1:]=body[y:,x0:w-d]
 out[y:,:x1]=lead[y:,p-x1:p]
 # The stationary glass title and back control transition natively. Only
 # the emerging rounded edge needs a continuation behind them.
 b=round(s*274)
 yy,xx=np.mgrid[:y,:b].astype('f')
 veil=np.clip((yy/s-135.)/49.,0.,1.)
 width=210.-166.*veil
 keep=1.-np.clip((xx/s-delta-width*.28)/(width*.48),0.,1.)
 keep=keep*keep*(3.-2.*keep)
 edge=cv.remap(start,np.maximum(xx-(delta-4)*s,0.),yy,cv.INTER_CUBIC)
 under=lead[:y,:b]
 t=np.clip((delta-xx/s),0.,1.)*veil
 patch=edge+(under.astype('f')-edge)*t[...,None]
 keep*=1.-np.clip((xx/s-41.)/8.,0.,1.)*veil
 out[:y,:b]=np.uint8(f[:y,:b]+(patch-f[:y,:b])*keep[...,None]+.5)
 return out
