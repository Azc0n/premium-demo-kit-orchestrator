import cv2 as cv,numpy as np,sys,os
from pathlib import Path
from functools import lru_cache
post=Path(os.environ['P'])/'pipeline/review5-ios/post'
sys.path.insert(0,str(post))
def plan(e):
 e.ios=True
 e.path=Path.cwd()/(e.key+'-sample.mp4')
 if e.key=='profile_badge':
  import badge6
  xs=np.load(Path(__file__).with_name('trace.npy'))/2
  filt=np.array([.017,.085,.234,.328,.234,.085,.017])
  delta=np.convolve(np.pad(xs,3,mode='edge'),filt,'valid')-xs
  edge=np.clip(np.minimum(xs,390.-xs)/22,0.,1.)
  badge6.offsets=lambda:delta*edge*edge*(3.-2.*edge)
 if e.key=='no_ads':
  import noads
  noads.assets=lambda: Path(os.environ['P'])/'pipeline/review5-android/clips/no_ads/assets'
  noads._I=[164,169.3,178.6,193.6,212.1,232.7,255.9,278.1,290.5,299.2,307,312.1,318.3,322.4,326,328.1,329.1,329.6,330.7,332.7,333.2,334.3,334.8,334.8,335.8,336]
def correct(edit,i,f):
 if edit.key=='profile_badge':
  import badge6
  return badge6.fix(edit,i,f)
 if edit.key=='no_ads':
  import noads
  return noads.fix(edit,i,f)
 if edit.key=='more_upload':
  import sendzip
  return sendzip.fix(edit,i,f)
 return f
