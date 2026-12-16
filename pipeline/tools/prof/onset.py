"""onset.py <raw.mp4> x y w h [thr]  (px of the raw frame): motion groups in that region with raw timestamps."""
import subprocess, sys, numpy as np
raw=sys.argv[1]; x,y,w,h=[int(v) for v in sys.argv[2:6]]; thr=float(sys.argv[6]) if len(sys.argv)>6 else 1.0
out=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=pts_time','-of','csv=p=0',raw],capture_output=True,text=True).stdout.replace(',','\n').split()
times=[float(t) for t in out if t]
p=subprocess.Popen(['ffmpeg','-v','quiet','-i',raw,'-fps_mode','passthrough','-vf',f'crop={w}:{h}:{x}:{y}','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
prev=None; i=0; ev=[]
while True:
    b=p.stdout.read(w*h)
    if len(b)<w*h: break
    a=np.frombuffer(b,np.uint8).astype(int)
    if prev is not None:
        d=np.abs(a-prev).mean()
        if d>thr: ev.append((i,round(times[i],3),round(float(d),1)))
    prev=a; i+=1
groups=[]
for e in ev:
    if groups and e[0]-groups[-1][-1][0]<=3: groups[-1].append(e)
    else: groups.append([e])
print('frames',i,len(times))
for g in groups: print(' start',g[0],'end',g[-1],'n',len(g))
