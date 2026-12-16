from paths import *
sys.path.insert(0,str(W/'focus/rl'))
from rlottie_python import LottieAnimation
a=LottieAnimation.from_tgs(str(W/'assets4/emoji/writing-hand-effect.tgs'))
def layer(f):
 return np.array(a.render_pillow_frame(f,width=522,height=522))
if __name__=='__main__':
 data=[layer(i)[:,:354] for i in range(92)]
 hits=[]
 b=sp.check_output(['ffmpeg','-v','error','-threads','2','-i',W/'four/ios/rich_formatting/trimmed.mp4','-vf','select=between(n\\,115\\,140),scale=in_color_matrix=bt709:in_range=tv,format=rgb24,crop=354:522:852:978','-fps_mode','passthrough','-frames:v','26','-f','rawvideo','-'])
 for n,frm in enumerate(np.frombuffer(b,'u1').reshape(-1,522,354,3)):
  pairs=[]
  for j in range(63,92):
   ref=data[j];use=(ref[:,:,3]>140)&(np.ptp(ref[:,:,:3],axis=2)>70)
   if use.sum()<6:continue
   q=ref[:,:,:3][use].astype('f')
   pairs.append((cv.absdiff(q,frm[use].astype('f')).mean(),j))
  v,j=min(pairs)
  print(115+n,j,round(v,2))
