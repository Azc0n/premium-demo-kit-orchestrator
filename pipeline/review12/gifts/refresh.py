"""Select the first refreshed grid frame from the original high-rate AVD capture."""
from pathlib import Path
import json
import numpy as np
import subprocess

OUT=Path(__file__).resolve().parents[3]/'.local/create12/gifts/Android/gifts/out'
# At each of these three moments the nominal sample was just before the
# grid refreshed. Its successor contains the actual intermediate pose.
REPLACEMENTS={559:2500,562:2519,614:2854}


def samples():
    raw=OUT/'gifts.android.en.raw.webm'
    picks=json.loads((OUT/'gifts.android.en.picks.json').read_text())['picks']
    assert all(picks[i-420]+1==n<picks[i-419] for i,n in REPLACEMENTS.items())
    cache=OUT/'gifts.android.en.refresh.npy'
    if cache.exists() and cache.stat().st_mtime_ns>raw.stat().st_mtime_ns:
        rgb=np.load(cache)
    else:
        sel='+'.join('eq(n,%d)'%n for n in REPLACEMENTS.values())
        filters=(f"select='{sel}',crop=1206:1809:0:0:exact=1,"
                 "scale=780:1170:in_color_matrix=bt601:in_range=tv:flags=lanczos+accurate_rnd+"
                 "full_chroma_int+full_chroma_inp,format=rgb24")
        buf=subprocess.check_output(['ffmpeg','-v','error','-threads','4','-filter_threads','3',
              '-i',str(raw),'-vf',filters,'-fps_mode','passthrough','-frames:v',str(len(REPLACEMENTS)),
              '-f','rawvideo','-'])
        rgb=np.frombuffer(buf,dtype='u1').reshape(len(REPLACEMENTS),1170,780,3)
        np.save(cache,rgb)
    return dict(zip(REPLACEMENTS,rgb))
