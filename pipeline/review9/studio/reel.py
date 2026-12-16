"""Even out the frame timing of the supplied 720p portrait movie before it
is loaded in the simulator. No client chrome, lettering or wallpaper enters
this pass. The source cycles between very short and long exposure steps.
"""
import sys
from pathlib import Path
import numpy as np
import cv2 as cv
import subprocess
cv.setNumThreads(1)
def build(src,output):
    v=cv.VideoCapture(str(src),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    rgb=[v.read()[1] for _ in range(480)]
    assert rgb[0].shape==(720,720,3)
    v.release()
    gray=np.stack([cv.resize(cv.cvtColor(im,cv.COLOR_BGR2GRAY),(360,360),interpolation=cv.INTER_AREA) for im in rgb])
    orig=np.array([cv.mean(cv.absdiff(a,b))[0] for a,b in zip(gray,gray[1:])])
    # Keep local acceleration, removing the uneven 24-to-60 cadence. The end
    # of the second shot is nearly stationary, so bridge its pause with the
    # very small movement recorded either side of the hold.
    speed=cv.GaussianBlur(orig[:,None],(1,17),2.68).ravel()
    t=np.interp(np.cumsum(speed)*(orig.sum()/speed.sum()),np.cumsum(orig),np.arange(1.,len(rgb)))
    t=np.r_[0.,t]
    print('clock offset',np.percentile(t-np.arange(len(rgb)),[0,50,100]))
    yy,xx=np.mgrid[:720,:720].astype('f')
    xy=np.dstack((xx,yy))
    flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    flow.setUseSpatialPropagation(True)
    cmd=['ffmpeg','-y','-v','error','-nostdin','-f','rawvideo','-pix_fmt','bgr24','-video_size','720x720',
        '-framerate','60','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv',
        '-c:v','libx264','-preset','medium','-threads','2','-crf','12','-pix_fmt','yuv420p',
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(output)]
    def sample(src,dst,dt):
        shift=flow.calc(gray[src],gray[dst],None)
        disp=cv.resize(shift,(720,720),interpolation=cv.INTER_LINEAR)
        return cv.remap(rgb[src],xy-disp*np.float32(dt*2.),None,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for i,r in enumerate(t):
            a,b=int(r),min(479,int(r)+1)
            k=r-a
            if k<.015:im=rgb[a]
            elif k>.985:im=rgb[b]
            else:im=cv.addWeighted(sample(a,b,k),1.-k,sample(b,a,1.-k),k,0.)
            encoder.stdin.write(im.tobytes())
        encoder.stdin.close()
        if encoder.wait()!=0:raise RuntimeError('Portrait export failed')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
