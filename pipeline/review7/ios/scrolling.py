"""Pixel-align the article's moving content to its measured eased scroll.
Stable system bars stay fixed. Soft edges stop at each toolbar."""
import cv2 as cv, numpy as np, json
from pathlib import Path
def smooth(x):
 t=np.clip(x,0.,1.)
 return t*t*(3-2*t)
def setup(edit):
 edit.shifts=json.loads(Path('trackeighth.json').read_text())
 edit.metadata.update(scroll_alignment=edit.shifts)
def custom(edit,i,f):
 if i<301 or i>525:return f
 dy=edit.shifts.get(str(i),0)
 if dy:
  if not hasattr(edit,'maps'):edit.maps={}
  if dy not in edit.maps:
   u=np.arange(len(f),dtype=np.float32)
   weight=smooth((u-366)/65)*smooth((1653-u)/105)
   yy=u-dy*weight
   x=np.arange(f.shape[1],dtype=np.float32)
   edit.maps[dy]=tuple(cv.convertMaps(*np.meshgrid(x,yy),cv.CV_16SC2))
  f=cv.remap(f,*edit.maps[dy],cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
 if i>365:
  # Use the bar from the same take at rest under the translucent
  # controls. Leave the preceding photo expansion unobstructed.
  toolbar=edit.still(525)[1566:]
  y=np.arange(1566,len(f),dtype=np.float32)
  amount=smooth((y-1566.)/108.)*smooth((i-365)/13)*smooth((525-i)/12)*.96
  amount=amount[:,None,None]
  f[1566:]=np.rint(f[1566:]*(1-amount)+toolbar*amount).astype('u1')
 return f
