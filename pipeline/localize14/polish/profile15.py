"""Use the original R13 profile material, preserving local names and the active glyph."""
from types import SimpleNamespace
import json
import sys
import cv2 as cv
import numpy as np
from overlay import ROOT

sys.path[:0]=[str(ROOT/'pipeline/review9/droid'),str(ROOT/'pipeline/review9/droid13')]
import r8pm,peer9

def decorative(t):
    path=t.raw/'profile.android.json'
    if t.ios or not path.exists():return False
    data=json.loads(path.read_text())
    return bool(data.get('contacts') and data['contacts'][0].get('profileBackgroundEmoji'))

class Profile:
    def __init__(self,t):
        # The avatar is settled by f57, but the tile scale can change
        # for another few frames. Recompute against the live profile
        # until the last unobscured state, before the menu starts moving.
        self.ref=t.frame(80)
        self.first=next((j for j,f in enumerate(t.stream(32,54),32)
                         if self.purple(f)>.83),54)
        self.last=next((j-1 for j,f in enumerate(t.stream(289,310),289)
                        if self.purple(f)<.84),307)
    @staticmethod
    def purple(f):
        s=f[82:132,136:646].astype('i2')
        return float((s[:,:,2]-s[:,:,0]>32).mean())
    def still(self,i):return self.ref
    def apply(self,i,f):
        if not self.first<=i<=self.last:return
        # The first expansion frame varies with AVD presentation.
        step=i-self.first+40
        if step>54 and i<=80:step=54
        if step==41:
            # Before the avatar settles, the corner tiles trail the
            # first profile spring by a fraction of a frame.
            self.intermediate(f)
            return
        if i==self.last-2:step=43
        if i==self.last-1:step=297
        if i==self.last:step=297
        r8pm.profile(self,min(step,297),f)

    @staticmethod
    def intermediate(f):
        h=424
        mask=np.zeros((h,780),'u1')
        dots=[(366,139),(279,84),(468,84),(204,138),(541,139),(96,244),
              (188,244),(561,244),(655,244),(203,348),(559,355),
              (276,398),(462,398),(295,178),(441,178),(367,367)]
        for x,y in dots:cv.circle(mask,(x,y),23,1,-1)
        reference=f[:h].astype('f')
        valid=1.-mask.astype('f')
        valid[:68]=0.
        valid[110:205,:120]=0.
        valid[110:205,-120:]=0.
        valid[317:411,200:525]=0.
        cv.circle(valid,(359,237),86,0,-1)
        cv.circle(mask,(359,237),81,0,-1)
        data=np.dstack((reference*valid[...,None],valid))
        base=cv.blur(cv.blur(data,(65,65)),(39,39))+.05*cv.blur(data,(151,137))
        alpha=np.minimum(1.,cv.distanceTransform(mask,cv.DIST_L2,5)/6.)
        alpha[341:,261:504]=0.
        target=base[:,:,:3]/np.maximum(.0001,base[:,:,3:])
        f[:h]=np.clip(.5+reference+(target-reference)*alpha[...,None],0,255).astype('u1')

class PaletteMaterial:
    def __init__(self,reference):
        peer9.prepare(self)
        # A star on the teal background can resemble white title ink.
        # Only preserve white where the same name is present on red too.
        bright=np.uint8(reference[376:440].mean(axis=2)>165.)
        self.title_ink=cv.dilate(bright,np.ones((3,3),'u1'))
    def clean(self,frame):
        # Sample the original colour at the same radial distance, avoiding
        # the whole area where translated names and statuses may be drawn.
        valid,alpha=self.peer_surface
        valid=valid.copy()
        valid[384:435,153:628]=0.
        valid[436:,263:517]=0.
        scene=frame[:len(alpha)].astype('f')
        samples=np.dstack((scene*valid[:,:,None],valid))
        wide=cv.blur(cv.blur(samples,(187,187)),(113,113))
        source=cv.blur(cv.blur(samples,(69,69)),(45,45))+.035*wide
        clean=source[:,:,:3]/np.maximum(.0001,source[:,:,3:])
        mask=alpha.copy()
        r,g,b=cv.split(scene)
        # Live yellow hand and white native title. Neither has a fixed x.
        title=np.s_[376:440,:]
        white=np.min((scene[title]-clean[title])/np.maximum(255.-clean[title],5.),axis=2)
        mask[title]*=np.where(self.title_ink,np.clip((.22-white)*8.,0.,1.),1.)
        hand=np.uint8((r[title]>198.)&(r[title]>b[title]+69.)&(g[title]>118.))
        mask[title]*=1.-cv.dilate(hand,np.ones((3,3),'u1'))
        mask[440:]=0.
        out=frame.copy()
        out[:len(mask)]=np.clip(.5+scene+(clean-scene)*mask[...,None],0.,255.).astype('u1')
        return out
