"""Publish local effects over measured, already-timed simulator exposures."""
from pathlib import Path
import sys,os
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'.local/create13'
R12=Path(os.environ.get('REVIEW12_HOME',ROOT.parent/'TG Premium Paywall Demo/Review-12'))
sys.path.insert(0,str(ROOT/'pipeline/review9/studio'))
from common import cv,np,engine,read,soft,blit,render
def publish(feature,edit):
    data=read(R12/'clips.json')
    items=next(s['tracks'] for s in data['shows'] if s['id']==feature)
    for p in sys.argv[1:] or ['iOS','Android']:
        shot=items[p]['new']
        src=R12/shot['file']
        import hashlib
        assert hashlib.sha256(src.read_bytes()).hexdigest()==shot['sha256']
        # Gesture rings in these masters are part of the recorded edit.
        # Keep the original timebase, no interpolation of the simulator UI.
        render(src,D/'edits'/shot['file'],shot['frames'],{"taps":[]},edit(p))
