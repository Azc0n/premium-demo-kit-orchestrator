"""Build reference inputs from the current capture on a clean replay."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
WORK=ROOT/'.local/locale14'

def channel_plate(platform):
    src=WORK/platform.lower()/'masters/en/no_ads.mp4'
    if not src.exists():raise FileNotFoundError('Capture en/no_ads on '+platform+' first')
    return src

def microphone(src):
    # Single glyph masks extracted from steady native Android UI. Only
    # numerals and separators are stored. Calculate the time directly from
    # the frame, never from the asynchronous microphone permission callback.
    digits={}
    with np.load(Path(__file__).with_name('voice-glyphs.npz'),allow_pickle=False) as font:
        seconds,tenths=font['seconds'],font['tenths']
    for i in range(304,399):
        tick=min(15,(i-300)//6)
        mask=np.hstack((seconds[tick//10],tenths[tick%10]))
        dx=0.
        visibility=1.
        if i<312:
            t=(312-i)/9.
            dx=24*t*t
            visibility=1.-t*t*(3.-2.*t)
        if i>=391:
            dx=(1,6,13,26,40,51,64,71)[i-391]
            visibility=(1.,.97,.90,.73,.57,.42,.26,.12)[i-391]
        ink=cv.warpAffine(mask,np.float32([[1,0,2+dx],[0,1,12]]),(169,62),flags=cv.INTER_CUBIC)
        digits[i]=np.broadcast_to((239.-ink.astype('f')*.936*visibility)[:,:,None],(62,169,3))
    label=src.frame(None,538)[918:942,454:532].astype('f')
    matte=np.array(json.loads(Path(__file__).with_name('duration.json').read_text()),'f')[:,:,None]/255.
    bg=label[:,62:65].mean(1,keepdims=True)
    ref=label[:,4:24].reshape(-1,3)
    ink=ref[np.argsort(ref[:,1])[:22]].mean(0)
    return digits,np.uint8(np.clip(.5+bg+(ink-bg)*matte,0,255))
