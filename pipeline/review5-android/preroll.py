from pathlib import Path
import numpy as np,os,json,subprocess
from recorder_adapter import capture_check
w=Path(os.environ['W']);d=w/'clips/more_upload/out'; src=str(d/'more_upload.android.en.')
raw=src+'raw.webm';p=json.load(open(src+'picks.json')); pts=np.array(capture_check.frame_pts(raw))
ids=[int(np.argmin(np.abs(pts-(p['start']+t*.1)))) for t in range(-32,0)]
assert len(set(ids))==len(ids) and max(ids)<p['picks'][0]
print('start',p['start'],'picks',ids)
select='+'.join(f'eq(n,{x})' for x in ids)
vf="select='%s',crop=1206:1809:0:813:exact=1,scale=780:1170:in_color_matrix=bt601:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24"%select
subprocess.run(['ffmpeg','-v','error','-threads','3','-filter_threads','1','-i',raw,'-an','-vf',vf,'-frames:v','32','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-y',str(w/'lead.rgb')],check=True)
(w/'lead.indices.json').write_text(json.dumps(ids))
