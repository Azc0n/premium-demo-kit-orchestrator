"""Retain the native tab drag. Close the gap exposing the stationary list between pages."""
import json,numpy as np,cv2 as cv
from pathlib import Path
def setup(edit):
 pos={int(i):v for i,v in json.loads(Path('page.json').read_text()).items()}
 edit.pages={}
 for i,(a,b,_) in pos.items():
  # Distribute each measured displacement across the neighboring 60-Hz slots.
  x=round(sum(w*pos.get(j,(a,b,0 if j<i else 1206))[2]for j,w in zip(range(i-2,i+3),[1,4,6,4,1]))/16.)
  edit.pages[i]=(a,b,x)
 edit.metadata['page_motion']=edit.pages
def custom(edit,i,f):
 if i not in edit.pages:return f
 a,b,x=edit.pages[i]
 p=edit.still(a);q=edit.still(b)
 start=637
 old=f[start:662].copy()
 f[start:,:1206-x]=p[start:,x:]
 f[start:,1206-x:]=q[start:,:x]
 ramp=np.linspace(0.,1.,25,dtype=np.float32)[:,None,None]
 f[start:662]=np.rint(old*(1-ramp)+f[start:662]*ramp).astype(np.uint8)
 return f
