"""Recover isolated sticker ticks, leaving the UI and text on their native clock."""
from pathlib import Path
import subprocess
import cv2 as cv
import numpy as np

# Actual AVD WebM indices. Adjacent source packets retain intermediate
# display ticks missed when sampling the entire screen on one clock.
ALT={'voice_to_text':{155:1275,176:1387,293:2050,299:2085,338:2311,450:2951}}


def originals(e,indices):
    path=Path(e.src.path).with_name(e.key+'.android.en.raw.webm')
    expr='+'.join(f'eq(n,{j})' for j in indices.values())
    filt=(f"select='{expr}',crop=1206:1809:0:0:exact=1,"
          "scale=780:1170:in_color_matrix=bt601:in_range=tv:"
          "flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24,settb=1/60,setpts=N")
    cmd=['ffmpeg','-v','error','-threads','3','-filter_threads','2','-i',path,'-an',
         '-vf',filt,'-frames:v',str(len(indices)),'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    samples=np.frombuffer(subprocess.check_output(cmd),'u1').reshape(len(indices),1170,780,3)
    return dict(zip(indices,samples))


def middle(a,b):
    # When the application itself skipped the update, register both
    # neighboring sticker images with symmetric subpixel motion.
    h,w=a.shape[:2]
    y,x=np.mgrid[:h,:w].astype('f')
    coords=np.stack([x,y],axis=2)
    def warp(start,end):
        model=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
        model.setFinestScale(0)
        field=model.calc(cv.cvtColor(start,cv.COLOR_RGB2GRAY),cv.cvtColor(end,cv.COLOR_RGB2GRAY),None)
        coords1=coords-field*.5
        field1=cv.remap(field,coords1,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        return cv.remap(start,coords-field1*.5,None,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    return cv.addWeighted(warp(a,b),.5,warp(b,a),.5,0.)


def apply(e,i,f):
    circle=False
    if e.key=='voice_to_text':
        if i in (155,158,163,170,176):
            regions=[(20,573,421,912)]
        elif i in (274,280,284,288,293,295,299):
            regions=[(26,574,494,1042)]
            circle=True
        elif i in (338,345):
            regions=[(17,200,426,560)]
        elif i==450:
            regions=[(17,200,428,412)]
        else:return f
    elif e.key=='infinite_reactions' and i==396:
        regions=[(102,581,586,924)]
    else:return f
    frame=f.copy()
    indices=ALT.get(e.key,{})
    if i in indices:
        if not hasattr(e,'alternates'):e.alternates=originals(e,indices)
        for x,y,r,b in regions:frame[y:b,x:r]=e.alternates[i][y:b,x:r]
    else:
        left,_,right=e.src.frames(e.geo.crop,i-1,3)
        for x,y,r,b in regions:frame[y:b,x:r]=middle(left[y:b,x:r],right[y:b,x:r])
    if circle:
        # Correct the speaker's video in the circle. Never resample its
        # elapsed time, caption, playback controls or surrounding UI.
        yy,xx=np.ogrid[574:1042,26:494]
        mask=np.clip((231.-np.hypot(xx-260.,yy-807.))/7.,0.,1.).astype('f')
        mask*=np.clip((995.-yy)/9.,0.,1.)
        area=frame[574:1042,26:494]
        orig=f[574:1042,26:494]
        area[:]=np.uint8(.5+orig+(area.astype('f')-orig)*mask[:,:,None])
    return frame
