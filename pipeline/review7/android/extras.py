"""Lift an alternative real exposure from the same logical frame interval."""
import sys,json,subprocess
from pathlib import Path
import cv2 as cv,numpy as np
def extract(d,changes):
 raw=next(d.glob('*.raw.webm'))
 picks=json.loads(next(d.glob('*.picks.json')).read_text())['picks']
 real={i:picks[i]+k for i,k in changes.items()}
 assert all(picks[i-1]<j<picks[i+1] for i,j in real.items())
 select='+'.join(f'eq(n,{n})' for n in real.values())
 crop='180' if 'effects.' in raw.name else '813' if 'more_upload.' in raw.name else '0'
 vf="select='%s',crop=1206:1809:0:%s:exact=1,scale=780:1170:in_color_matrix=bt601:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24"%(select,crop)
 vid=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-threads','3','-filter_threads','1','-i',str(raw),'-an','-vf',vf,'-fps_mode','passthrough','-frames:v',str(len(real)),'-pix_fmt','rgb24','-f','rawvideo','-'])
 arr=np.frombuffer(vid,'u1').reshape(len(real),1170,780,3)
 for i,f in zip(real,arr):assert cv.imwrite(str(d/f'exposure-{i}.png'),cv.cvtColor(f,cv.COLOR_RGB2BGR))
 (d/'exposures.json').write_text(json.dumps(real,indent=2)+'\n')
 print(raw.name,real)
if __name__=='__main__':
 folder=Path('proj/pipeline/review5-android/bench')/sys.argv[1]/'clips'/sys.argv[2]/'out'
 extract(folder,{int(i):int(k) for i,k in (s.split(':')for s in sys.argv[3:])})
