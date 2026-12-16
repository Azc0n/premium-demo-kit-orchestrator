from rsrc import *
q=s()
v0=None;d=0;motion={}
for i in range(315,721):
 v=q[i][:,:,1].copy()
 if v0 is not None:
  m=cv.matchTemplate(v0[300:985,10:-10],v[364:864,10:-10],cv.TM_CCOEFF_NORMED)
  n=int(m.argmax())-64
  if m.max()<.8:print('low',i,n,round(float(m.max()),3))
  d+=n
 motion[i]=d
 v0=v
print({i:motion[i]-motion[340]+274*-1 for i in [315,320,330,340,345,351,358,375,391,401,420,445,460,470,480,490,500,508,513,520,525,534,546,564,576,590,606,615,631,640,658,680,690,720]})
np.save('docpath.npy',np.array(list(motion.values()))-motion[340]-274)
