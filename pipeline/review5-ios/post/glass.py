from paths import *
from cuts import curve
def match(self,i,f):
 s=f.shape[1]/402.
 if 715<=i<733:
  before=self.still(714)
  u=(0,.018,.04,.09,.13,.21,.28,.38,.46,.526,.648,.737,.8,.86,.93,.965,.995,1)[i-715]
  y1=round(123*s);y2=round(136*s)
 elif 906<=i<924:
  before=self.still(905)
  u=curve((i-905)/18.)
  y1=round(60*s);y2=round(122*s)
 else:return f
 alpha=np.clip((y2-np.arange(y2,dtype='f'))/(y2-y1),0,1)
 alpha=(1.-u)*(alpha*alpha*(3.-2.*alpha))[:,None,None]
 f[:y2]=np.uint8(f[:y2]+(before[:y2].astype('f')-f[:y2])*alpha+.5)
 return f
