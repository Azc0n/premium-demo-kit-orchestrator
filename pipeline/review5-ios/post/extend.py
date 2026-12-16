from paths import *
def flong(self,tag,i,fr):
 h,w=fr.shape[:2]
 source=W/json.load(open(W/'four/catalog.json'))[self.pl+'/'+self.key]['src']
 fn=V/'extended'/self.pl/(self.key+'-'+tag+str(i)+'.rgb')
 hh=int(w*2.14)//2*2
 if fn.exists():out=fn.read_bytes()
 else:
  if self.ios:
   original=source/tag/'take.mp4'; pos=i; vf='crop=1206:'+str(hh)+':0:0:exact=1,scale=in_color_matrix=bt709:in_range=tv'
  else:
   original=next(source.glob('*en'+tag+'.raw.webm'))
   pos=json.load(open(next(source.glob('*en'+tag+'.picks.json'))))['picks'][i]
   vf='scale=780:1696:in_color_matrix=bt601:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,crop=780:'+str(hh)+':0:0:exact=1'
  cmd=['ffmpeg','-v','error','-threads','2','-filter_threads','1','-i',str(original),'-vf','select=eq(n\\,'+str(pos)+'),'+vf+',format=rgb24','-frames:v','1','-an','-f','rawvideo','-']
  out=sp.check_output(cmd);fn.parent.mkdir(exist_ok=True,parents=True);fn.write_bytes(out)
 q=np.frombuffer(out,'u1').reshape(hh,w,3).copy()
 dev=cv.absdiff(q[:h],fr);print('alignment',self.pl,i,round(dev.mean(),2),round(dev[-16:].mean(),2),flush=True)
 if dev[-16:].mean()>4:raise ValueError('extension mismatch')
 q[:h]=fr
 return q
