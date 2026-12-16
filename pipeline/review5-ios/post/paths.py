from pathlib import Path
import sys,os,subprocess as sp,json,time,re,math,shutil,hashlib
V=Path(__file__).parent.resolve()
W=V.parent; OUT=W.parent/'outputs'
O=OUT/'Review-5'
R=OUT/'Review-4'
P=Path(os.environ['PW']); REFS=P/'premium_promo_videos';AND=W/'android6'
sys.path.insert(0,str(V/'lib'))
import cv2 as cv,numpy as np
cv.setNumThreads(1)
from PIL import Image,ImageDraw,ImageFont
keys=sorted(p.stem for p in (R/'Android').glob('*.mp4'))
def video(k,pl,model='base'):
 if model=='new':return O/pl/(k+'.mp4')
 if model=='ref':return REFS/pl.lower()/(k+'.mp4')
 if model=='base':return R/pl/(k+'.mp4')
 if model=='test':
  if pl=='Android':return AND/'candidates'/(k+'.mp4')
  else:return V/'candidates'/(k+'.mp4')
 return Path(model)
def frames(p,width=160,gray=False,sel=None,crop='',stamp=0,limit=None):
 vf=[]
 if sel: vf.append("select='"+'+'.join('eq(n\\,%d)'%i for i in sel)+"'")
 if crop:vf.append(crop)
 vf.extend([f'scale={width}:{round(width*1.5)}:flags=area','format='+('gray' if gray else 'rgb24')])
 command=['ffmpeg','-v','error','-nostdin','-threads','2','-filter_threads','1']
 if stamp:command+=['-ss',str(stamp/60)]
 command+=['-i',p,'-vf',','.join(vf),'-fps_mode','passthrough','-an']
 if limit:command+=['-frames:v',str(limit)]
 out=sp.check_output(command+['-enc_time_base','1:6000','-f','rawvideo','-'])
 return np.frombuffer(out,'u1').reshape(-1,round(width*1.5),width,*(() if gray else (3,)))
def display(k,sel,rows=('ref','base'),pl='Android',width=154,name='m'):
 sel=sorted(set(sel))
 h=round(width*1.5)
 a=Image.new('RGB',(len(sel)*(width+2),len(rows)*(h+21)),'#1a192a')
 draw=ImageDraw.Draw(a)
 for y,item in enumerate(rows):
  p=video(k,pl,item)
  for x,frame in enumerate(frames(p,width,False,sel=sel)):
   a.paste(Image.fromarray(frame),(x*(width+2),y*(h+21)+20))
   draw.text((x*(width+2)+3,y*(h+21)+2),str(sel[x])+'  '+(str(item) if len(str(item))<14 else 'take'),fill='white')
 a.save(V/'qa'/f'{name}-{k}.jpg', quality=92)
if __name__=='__main__':display(sys.argv[1],list(map(int,sys.argv[2].split(','))),sys.argv[3].split(','),sys.argv[4],int(sys.argv[5]))
