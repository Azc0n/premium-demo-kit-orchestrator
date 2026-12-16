from pathlib import Path
import numpy as np,os,json,subprocess
from recorder_adapter import capture_check
w=Path(os.environ['W']);d=w/'clips/more_upload/out'; src=str(d/'more_upload.android.en.')
raw=src+'raw.webm';p=json.load(open(src+'picks.json')); pts=np.array(capture_check.frame_pts(raw))
end=p['picks'][0]
ids=[]
for n in range(1,33):
 j=min(end-1,int(np.argmin(np.abs(pts-(p['start']-n*7./60.)))))
 ids.insert(0,j)
 end=j
print('preroll PTS maximum shift',float(np.abs(pts[ids]-p['start']-np.arange(-32,0)*7./60).max()))
assert len(set(ids))==len(ids) and max(ids)<p['picks'][0]
print('start',p['start'],'picks',ids)
select='+'.join(f'eq(n,{x})' for x in ids)
vf="select='%s',crop=1206:1809:0:738:exact=1,scale=780:1170:in_color_matrix=bt601:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24"%select
subprocess.run(['ffmpeg','-v','error','-threads','3','-filter_threads','1','-i',raw,'-an','-vf',vf,'-frames:v','32','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-y',str(w/'lead.rgb')],check=True)
(w/'lead.indices.json').write_text(json.dumps(ids))
