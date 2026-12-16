"""Use the device frames immediately before a take's first display tick."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import subprocess
import numpy as np


def source(raw):
    stem=raw.with_suffix('')
    picks=json.loads(stem.with_suffix('.picks.json').read_text())
    scale=json.loads(stem.with_suffix('.take.json').read_text())['timeScale']
    lines=subprocess.check_output(['ffmpeg','-v','error','-i',str(raw),'-map','0:v:0','-c','copy','-f','framecrc','-']).decode().splitlines()
    tb=Fraction(next(z for z in lines if z.startswith('#tb 0:')).split(':')[-1].strip())
    pts=np.array(sorted(int(z.split(',')[2])*float(tb) for z in lines if z and not z.startswith('#')))
    if len(pts)!=picks['raw_frames']:raise ValueError('Invalid AVD packet count')
    return picks,scale,pts


def selection(raw,n):
    picks,scale,pts=source(raw)
    moments=picks['start']+np.arange(-n,1)*scale/60.
    ids=[int(np.argmin(abs(t-pts)))for t in moments]
    ids[-1]=picks['picks'][0]
    if np.min(np.diff(ids))<=0:raise ValueError('Non-increasing AVD pre-roll sample')
    return ids


def get(e,n):
    from edits import recorded_frames
    path=Path(e.src.path).with_name(e.key+'.android.en.raw.webm')
    sha=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(2**21),b''):sha.update(block)
    return list(recorded_frames(e,selection(path,n),sha.hexdigest()))
