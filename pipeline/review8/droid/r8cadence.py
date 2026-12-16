"""Recover isolated missed device updates, inside the moving area only."""
import cv2 as cv
import numpy as np

regions={
 'effects':{435:(137,129,780,767),
            808:(48,342,780,1170),1006:(10,348,780,1170)},
 'more_upload':{330:(75,274,532,622)},
 'last_seen':{762:(381,205,728,589),931:(381,205,726,591)},
 'translations':{461:(52,787,557,1062)},
 'wallpapers':{37:(303,634,767,1007),61:(304,634,766,1007),622:(306,336,764,700)}
}
def extra(key):
 return [n+d for n in regions.get(key,{}) for d in (-1,1)]
def middle(a,b):
 ga,gb=[cv.cvtColor(x,cv.COLOR_RGB2GRAY)for x in (a,b)]
 dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
 flow=dis.calc(ga,gb,None)
 rev=dis.calc(gb,ga,None)
 y,x=np.indices(ga.shape).astype('f')
 grid=np.dstack([x,y])
 left=cv.remap(a,grid-flow*.5,None,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
 right=cv.remap(b,grid-rev*.5,None,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
 return cv.addWeighted(left,.5,right,.5,0.)

def repair(self,i,f):
 target=regions.get(self.key,{}).get(i)
 if not target or i in self.exposures:return f
 x,y,r,b=target;roi=np.s_[y:b,x:r]
 f[roi]=middle(self.still(i-1)[roi],self.still(i+1)[roi])
 return f
