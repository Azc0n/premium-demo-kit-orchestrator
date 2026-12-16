from paths import *
def boxes(frm,ios,solo):
 h,w=frm.shape[:2];s=w/402
 lower=round((147 if ios else 142)*s)
 # Locate the real message bubbles, even while the last one is in motion.
 mask=np.uint8((frm[lower:].min(2)>219)&(np.ptp(frm[lower:],2)<28))*255
 t=round(s*2.1)//2*2+1
 mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((t,t),'u1'))
 cs,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
 out=[]
 for q in cs:
  x,y,r,b=cv.boundingRect(q)
  if r<130*s or b<47*s or x>100*s:continue
  if cv.contourArea(q)<.35*r*b:continue
  out.append((round(x/s),round((y+lower)/s),round((x+r)/s),round((b+y+lower)/s)))
 return sorted(out)
if __name__=='__main__':
 ids=[89,93,96,100,105,110,115,120,124,127,129,130,131,133,137,295,301,303,306,312,320,324,326,328,330,333,336,339,449,457,464,470,473,478,482,485,489,492,495,500]
 for pl in ['iOS','Android']:
  a=frames(video('translations',pl),402,sel=ids)
  for i,x in zip(ids,a):print(pl,i,boxes(x,pl=='iOS',i<200))
