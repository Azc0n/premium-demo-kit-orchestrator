from measure import *
def rank(k,pl,m):
 z=np.load(output(k,pl,m));v=z['stats']
 n=len(v)
 spd=v[:,6]; dist=np.maximum(np.abs(v[:,4]),np.abs(v[:,5]))
 d=np.maximum(spd*.75,dist)
 smooth=np.convolve(d,[.25,.5,.25],'same')
 sel=[]
 a=np.abs(np.diff(d,prepend=0));acc=np.abs(np.diff(d,n=2,prepend=[0,0]))
 flash=np.minimum(z['energy'][1:],z['energy'][:-1]);inv=np.where((z['across']<flash*.55)&(flash>5),flash,0).mean((1,2))
 for i in np.argsort(-smooth):
  if smooth[i]<3:break
  if len(sel)>=6:break
  if all(abs(i-f[0])>22 for f in sel):
   L=i;R=i
   while L>0 and smooth[L]>max(.23,smooth[i]*.11):L-=1
   while R<n-1 and smooth[R]>max(.23,smooth[i]*.11):R+=1
   sel.append((int(i+1),int(round(smooth[i])),int(R-L-1)))
 sel.sort()
 return [float(d.max()),float(a.max()),float(v[:,0].max()),float(inv.max()),float(np.argmax(inv)+1),sel]
if __name__=='__main__':
 for pl in ['iOS','Android']:
  print(pl)
  for k in keys:
   m=sys.argv[1:] or ['ref','base']
   if not all(output(k,pl,a).exists() for a in m):continue
   l=[rank(k,pl,a)for a in m]
   print(k.ljust(25),*['%2d/%2d/%2d/'%tuple(z[:3])+' '.join('%d*%dx%d'%p for p in z[-1]) for z in l],sep=' | ')
