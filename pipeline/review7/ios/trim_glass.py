import cv2 as cv,numpy as np
def s(x):
 x=np.clip(x,0.,1.)
 return x*x*(3-2*x)
def mix(a,b,t):return cv.addWeighted(a,1-t,b,t,0)
def fix(edit,i,f):
 k=edit.key
 if k=='quick_replies' and i in edit.metadata.get('hand_only',[]):
  from motion import between
  cut=np.s_[322:743,12:470]
  f[cut]=between(edit.still(i-1)[cut],edit.still(i+1)[cut])
 if k=='wallpapers' and edit.revision=='v2' and 530<=i<547:
  held=edit.still(529)
  # Native bars see the new wallpaper before the backdrop fades in.
  # Apply the same 17-frame change to the blur in both bars.
  y=np.arange(len(f),dtype=np.float32)
  blur=s((409-y)/62.)+s((y-1548)/52.)
  v=(blur*(1-s((i-529)/18.)))[:,None,None]
  f=np.rint(f*(1-v)+held*v).astype(np.uint8)
 if k=='business_links' and edit.revision=='v2' and 88<=i<98:
  bar=np.s_[133:202,:]
  f[bar]=mix(f[bar],edit.still(99)[bar],s((i-88)/10))
 if k=='business_bots' and edit.revision in ('v3','v4') and 274<=i<300:
  # Keep header and avatar in place while the native button is pressed.
  before=edit.still(272)
  after=edit.still(300)
  y=np.arange(330,522,dtype=np.float32)
  region=np.s_[330:522,:]
  ramp=s((y-330.)/16.)*s((522.-y)/16.)
  card=mix(before[region],after[region],s((i-274)/24.))
  area=np.s_[104:156,183:665]
  label0=before[region][area];label1=after[region][area]
  bg=cv.resize(before[426:430,183:665],(482,52))
  if edit.revision=='v4':
   mask=cv.dilate((label0[...,1]<198).astype('u1'),np.ones((5,5),'u1'))
   bg=cv.inpaint(label0,mask,5,cv.INPAINT_NS)
   if 277<=i<291:
    # The app crossfades two entire buttons. Fade the labels separately
    # with their own sampled blue interiors rather than stacking glyphs.
    box=np.s_[402:448,846:993]
    base=f[397:400,846:993].mean(axis=0,dtype='f')
    base=cv.GaussianBlur(base[None],(29,1),0)
    alpha=s((281-i)/4.) if i<281 else s((i-281)/8.)
    ref=edit.still(276) if i<281 else after
    tone=ref[box].astype('f')
    col=ref[397:400,846:993].mean(axis=0,dtype='f')
    f[box]=np.clip(np.rint(base+(tone-col)*alpha),0,255).astype('u1')

  card[area]=mix(label0,bg,s((i-276)/6.)) if i<=282 else mix(bg,label1,s((i-282)/8.))
  x=np.arange(1206,dtype=np.float32)
  button=s((x-738.)/36.)*s((1050.-x)/25.)
  on=s((y-27-330.)/20.)*s((498.-y)/20.)
  w=(ramp[:,None]*(1-on[:,None]*button[None,:]))[:,:,None]
  f[region]=np.rint(card*w+f[region]*(1-w)).astype(np.uint8)
 return f
