from paths import *
import normalize,traceback,functools
import capture
def stats(l):
 d=np.diff(l)
 return [round(float(x),3) for x in [d.min(),np.median(d),d.max()]]
def sample(k,new=False):
 d=(V if new else W)/'ios'/k
 raw=d/'take.raw.mp4'
 top=capture.recipes[k]['region']=='top'
 m=np.array(json.load(open(d/('trimmed.map.json' if (d/'trimmed.map.json').exists() else 'mapping.json'))))
 t=np.array(normalize.frame_times(str(raw)))*60
 img=frames(raw,200,True,crop='crop=1206:1809:0:'+('0' if top else '813'))
 if abs(len(t)-len(img))<=2:t=t[:len(img)]
 assert max(m)<min(len(t),len(img)) and abs(len(t)-len(img))<=2
 @functools.lru_cache(None)
 def delta(a,b):return float(cv.absdiff(img[a],img[b]).mean())
 def changes(mm):return np.array([delta(a,b) for a,b in zip(mm,mm[1:])])
 def stops(f):
  local=np.minimum(f[:-2],f[2:])
  return np.where((f[1:-1]<local*.21)&(local>.32))[0]+2
 old=changes(m)
 z=stops(old)
 # For each local dip, consider other samples from that refresh. Keep all
 # other samples, including authored cuts, tap timing and the seams.
 windows=[]
 for i in z:
  if i<6 or i>len(m)-6:continue
  left,right=i-5,i+4
  if k=='advanced_chat_management' and i<75:continue
  if k=='no_ads' and not new and 190<=i<=200:continue
  if windows and left<=windows[-1][1]:windows[-1][1]=right
  else:windows.append([left,right])
 out=m.copy()
 for lo,hi in windows:
  if m[hi]-m[lo]<hi-lo:continue
  # The original simulator can vary from one to four samples per 60 Hz tick.
  # Include only native pictures within 1.12 ticks of their timestamp.
  target=t[m]
  states={m[lo]:(0,[m[lo]])}
  for i in range(lo+1,hi+1):
   poss=[m[i]] if i==hi else range(max(m[lo]+i-lo,np.searchsorted(t,target[i]-1.12)),min(m[hi]+i-hi+1,np.searchsorted(t,target[i]+1.12,'right')))
   f=old[max(0,i-4):i+3]
   typical=max(.035,np.percentile(f,62))
   weight=np.clip(typical/.35,0.,1.)
   newstates={}
   for b in poss:
    cost=.45*(t[b]-target[i])**2+.073*(b!=m[i]);opts=[]
    for a,(score,idx) in states.items():
     if a>=b:continue
     x=delta(a,b)/typical
     prior=delta(idx[-2],a)/typical if len(idx)>1 else 1.
     penalty=3*max(0,1-x*2.3)**2+.08*min(2,abs(x-1))**2+.09*min(2,abs(x-prior))**2
     if len(idx)>1 and x>.55 and prior>.55 and delta(idx[-2],b)<.2*min(prior,x)*typical:penalty+=16
     opts.append((score+cost+penalty*weight,idx+[b]))
    if opts:newstates[b]=min(opts)
   states=newstates
  if not states:continue
  mm=states[m[hi]][1]
  after=changes(mm)
  before=old[lo:hi]
  def st(f):
   return np.maximum(0,1-f[1:-1]*3/np.maximum(.1,np.minimum(f[:-2],f[2:])))*np.minimum(f[:-2],f[2:]).clip(0,4)
  if st(after).sum()+.2<st(before).sum() and after.max()<1.21*before.max()+.3 and len(stops(after))<len(stops(before)):
   out[lo:hi+1]=mm
 # Move a repeated native phase to an adjacent rest. On slow pans,
 # simctl can quantize two successive times to the same source frame.
 # Keep natural playback for embedded camera and movie frames.
 if k not in ['no_ads','faster_download','advanced_chat_management']:
  def adjust(g):
   avg=np.minimum(g[:-2],g[2:])
   z=np.maximum(0,(avg*.23-g[1:-1])/.23)
   return float(z[avg>.31].sum()),int((z[avg>1.6]>0).sum())
  z=changes(out)
  if adjust(z)[1]>adjust(old)[1]:out=m.copy()
  for i in stops(changes(out)):
   z=changes(out)
   if i<3 or i>=len(out)-4 or min(z[i-2],z[i])<.69 or z[i-1]>.16*min(z[i-2],z[i]):continue
   if k=='animated_userpics' and i>231:continue
   winlo,winhi=max(0,i-71),min(len(out),i+72)
   win=out[winlo:winhi];ref=changes(win);cur,major=adjust(ref)
   best=cur;replace=None
   for side in [-1,1]:
    for j in range(i+side,winlo+1 if side==-1 else winhi-2,side):
     if max(z[j-2],z[j-1])>.46:continue
     cand=win.copy()
     if side==-1:cand[j-winlo:i+1-winlo]=win[j-1-winlo:i-winlo]
     else:cand[i-winlo:j-winlo]=win[i+1-winlo:j+1-winlo]
     # Do not remove a real subtitle, start/end pose, or short transition.
     if delta(out[i-1],out[i])>.26:continue
     e=changes(cand)
     score,ma=adjust(e)
     score+=.002*abs(i-j)
     if ma>major or score+.15>=best or e.max()>ref.max()*1.08+.20:continue
     if abs(t[cand]-t[win])[abs(t[cand]-t[win])>1.7].size>2:continue
     replace=cand;best=score
   if replace is not None:out[winlo:winhi]=replace
 z=stops(old)
 q=changes(out)
 assert np.all(np.diff(out)>=0)
 changed=np.where(m!=out)[0]
 print(k, len(z),'->',len(stops(q)),'major',len([x for x in z if min(old[x],old[x-2])>2]),'->',len([x for x in stops(q) if min(q[x],q[x-2])>2]),'adjusted',len(changed),changed.tolist()[:25],flush=True)
 if not changed.size:return
 b=V/'ios'/k
 if not new:
  if not b.exists():sp.run(['cp','-cR',d,b],check=True)
  elif (b/'take.json').read_bytes()!=(d/'take.json').read_bytes():raise RuntimeError('Conflicting take')
 (b/'better.map.json').write_text(json.dumps(out.tolist()))
 (b/'old.map.json').write_text(json.dumps(m.tolist()))
 if os.environ.get('RENDER')=='1':render(k)
def render(k):
 b=V/'ios'/k;raw=b/'take.raw.mp4'
 m=json.loads((b/'better.map.json').read_text())
 if (b/'trimmed.mp4').exists() and not (b/'first.mp4').exists():(b/'trimmed.mp4').rename(b/'first.mp4')
 out=b/'trimmed.mp4'
 assert normalize.encode(str(raw),normalize.probe(str(raw)),m,str(out))==len(m)
 (b/'trimmed.map.json').write_text(json.dumps(m))
 if (b/'final_taps.json').exists():shutil.copyfile(b/'final_taps.json',b/'custom.json')
 sp.run(['zsh',V/'finish.zsh',k],check=True,env={**os.environ,'W':str(V)})
if __name__=='__main__':
 for k in sys.argv[1:]:
  try:
   if k.startswith('make:'):render(k[5:])
   elif k.startswith('new:'):sample(k[4:],True)
   else:sample(k)
  except Exception:traceback.print_exc()
