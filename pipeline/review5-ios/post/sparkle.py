from phase import *
from concurrent.futures import ThreadPoolExecutor
def detect(args):
 pl,k=args
 f=video(k,pl,'new')
 cache=V/'qa'/('spark-'+pl+'-'+k+'.json')
 sha=hashlib.sha256(f.read_bytes()).hexdigest()
 if cache.exists():
  r=json.load(open(cache))
  if r['hash']==sha:return r['hits']
 m=frames(f,390,True)
 assert len(m)==json.load(open('refs.json'))[pl+'/'+k][0]
 out=[]
 last=cv.absdiff(m[1],m[0])
 for i in range(1,len(m)-1):
  nxt=cv.absdiff(m[i+1],m[i])
  score=cv.min(nxt,last)
  last=nxt
  if cv.countNonZero(cv.compare(score,38,cv.CMP_GT))<90:continue
  hold=cv.absdiff(m[i+1],m[i-1])
  undo=cv.compare(hold,9,cv.CMP_LT)
  inv=cv.bitwise_and(cv.compare(score,38,cv.CMP_GT),undo)
  if cv.countNonZero(inv)<90:continue
  # Reject legitimate transitions where the rest of the tile has also moved.
  area=(37,27)
  recover=cv.boxFilter(inv,-1,area)
  block=cv.boxFilter(undo,-1,area)
  nearby=cv.compare(block,207,cv.CMP_GT)
  _,strength,_,pt=cv.minMaxLoc(recover,mask=nearby)
  if strength>=23:out.append([int(strength),pl,k,i,*pt])
 cache.write_text(json.dumps({'hash':sha,'hits':out}))
 return out
if __name__=='__main__':
 todo=[(pl,k) for pl in ('Android','iOS') for k in keys if video(k,pl,'new').exists()]
 hits=[]
 with ThreadPoolExecutor(int(os.getenv('J','2'))) as pool:
  for r in pool.map(detect,todo):
   hits+=r
   if r:print(len(r),max(r),flush=True)
 print('regions',len(hits))
 for r in sorted(hits,reverse=True)[:35]:print(r)
 (V/'sparks.json').write_text(json.dumps(sorted(hits,reverse=True)))
