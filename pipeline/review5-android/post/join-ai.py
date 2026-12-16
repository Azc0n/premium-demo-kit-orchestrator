"""Splice two lossless 60fps phone takes at matching phases. Arguments are the original cuts and a new output."""
import sys,json,hashlib,subprocess as sp
from pathlib import Path
a,b,c=map(Path,sys.argv[1:]);k,l,n=761,1056,1200
def inspect(p):
 s=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams'][0]
 assert (s['r_frame_rate'],int(s['nb_frames']),s['width'],s['height'],s['pix_fmt'])==('60/1',n,780,1170,'gbrp')
for p in (a,b): inspect(p)
assert not c.exists()
graph=(f'[0:v]split=2[first][tail];[first]trim=start_frame=0:end_frame={k},setpts=PTS-STARTPTS[a];'
       f'[1:v]trim=start_frame={k}:end_frame={l},setpts=PTS-STARTPTS[b];[tail]trim=start_frame={l}:end_frame={n},setpts=PTS-STARTPTS[c];'
        '[a][b][c]concat=n=3:v=1:a=0,settb=1/60,setpts=N[out]')
sp.run(['ffmpeg','-v','error','-threads','2','-i',a,'-threads','2','-i',b,'-filter_complex_threads','2','-filter_complex',graph,'-map','[out]','-an','-c:v','libx264rgb','-crf','0','-threads','4','-preset','ultrafast','-g','30','-enc_time_base','1:60','-video_track_timescale','60000',c],check=True)
inspect(c)
def info(p):
 with open(p,'rb') as fp:return {'file':str(p.parent.name+'/'+p.name),'sha256':hashlib.sha256(fp.read()).hexdigest()}
c.with_suffix('.join.json').write_text(json.dumps({'fps':60,'range_format':'zero-based inclusive','sources':{'ai26':info(a),'ai29':info(b)},'ranges':[[0,k-1,'ai26'],[k,l-1,'ai29'],[l,n-1,'ai26']],'result':info(c)},indent=2))
