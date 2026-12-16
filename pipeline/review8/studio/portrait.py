"""Edit the portrait sequence on its measured clock. Each chosen frame comes
from one whole refresh of the real device. No intermediate poses are drawn.
"""
from common import *
from functools import lru_cache
from math import log
from itertools import groupby
from subprocess import Popen, PIPE, DEVNULL
import sample8
from sample8 import norm

def fit(takes,dest,windows):
    # Input ranges are measured clear runs of each live take. The same timed
    # movie ran in each. Splice only at compatible positions between gestures.
    thumb={};clock={};base={}
    for key in dict.fromkeys(w[0] for w in windows):
        p=takes/key/'animated_userpics'
        base[key],thumb[key],clock[key]=sample8.probe(p)
    def time(ix):return float(clock[ix[0]][ix[1]])
    @lru_cache(maxsize=20000)
    def delta(a,b,mode):
        if a==b:return 0.
        im=cv.absdiff(thumb[a[0]][a[1]],thumb[b[0]][b[1]])
        if mode==0:return cv.mean(im[132:177,0:42])[0]
        if mode==1:return cv.mean(im[:170])[0]
        return cv.mean(im)[0]
    def band(i):return 0 if i<121 else 1 if 270<=i<=446 else 2
    def states(i):
        for ri,(key,first,last) in enumerate(windows):
            if first<=i<=last:
                radius=.92 if i in (0,479)else 3.2
                l,h=np.searchsorted(clock[key],[i-radius,i+radius])
                for k in range(l,h):yield ri,(key,k)
    def noise(i):
        return .029 if i<121 else .041
    typical=[]
    for i in range(1,480):
        key=next(k for k,start,end in windows if start<=i<=end)
        a,b=base[key][i-1:i+1]
        typical.append(delta((key,a),(key,b),band(i)))
    typical=[typical[0]]+typical
    link=[]
    prev={q:(abs(time(q[1])),q)for q in states(0)}
    for i in range(1,480):
        ahead={}
        m=max(.185,float(np.median(typical[max(1,i-4):i+5])))
        mode=band(i)
        for this in states(i):
            q,ix=this
            options=[]
            for last,(cost,grand) in prev.items():
                r,lx=last
                if q<r or q>r+1 or (q==r and lx[1]>ix[1]):continue
                dt=time(ix)-time(lx)
                a=delta(grand[1],lx,mode)
                b=delta(lx,ix,mode)
                c=delta(grand[1],ix,mode)
                eps=noise(i)
                pause=67.*max(0.,1.-b/(.34*m))**2
                if b<.083 and mode in (0,1):pause+=22.
                if b<.01:pause+=14.
                velocity=min(3.,abs(log((b+eps)/(m+eps))))**2
                jerk=min(3.,abs(log((b+.067)/(a+.067))))**2
                flip=18.*max(0.,1.-c/(min(a,b)+eps))**2
                smooth=.71*velocity+.93*jerk+pause+flip
                score=smooth+.09*min(4.,abs(dt-1))**2+.18*(time(ix)-i)**2
                options.append((cost+score,last))
            if options:ahead[this]=min(options)
        if not ahead:raise RuntimeError(('no valid path',i))
        link.append({q:v[1]for q,v in ahead.items()})
        prev=ahead
    ix=min(prev,key=lambda q:prev[q][0])
    seq=[ix]
    for rec in reversed(link):
        ix=rec[ix];seq.append(ix)
    frames=[q[1]for q in reversed(seq)]
    assert len(frames)==480
    write(dest/'portrait.json',frames)
    changes=[delta(frames[i-1],frames[i],band(i))for i in range(1,len(frames))]
    write(dest/'steps.json',dict(selected=[0]+changes))
    print('splices',[(i,k) for i,(k,j) in enumerate(frames) if i==0 or frames[i-1][0]!=k])
    print('quiet',[(j+1,round(x,3))for j,x in enumerate(changes)if x<.10],flush=True)
    print('timing',np.percentile([time(q)-i for i,q in enumerate(frames)],[0,20,50,80,100]),flush=True)
    return frames

def encode(seq,src,output):
    """Stream selected YUV planes unmodified to a lossless temporary file."""
    first=src[seq[0][0]]
    info=norm.probe(str(first))
    assert (info['width'],info['height'])==(1206,2622)
    total=info['width']*info['height']*3//2
    cmd=[norm.FFMPEG,'-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','1206x2622','-r','60',
         '-color_primaries','smpte432','-color_trc','iec61966-2-1','-colorspace','bt709','-color_range','tv',
         '-i','-','-c:v','libx264','-threads','3','-preset','ultrafast','-crf','0','-pix_fmt','yuv420p',
         '-x264-params','colorprim=smpte432:transfer=iec61966-2-1:colormatrix=bt709:range=tv',str(output)]
    count=0
    with Popen(cmd,stdin=PIPE) as enc:
        for k,group in groupby(seq,key=lambda x:x[0]):
            file=src[k]
            chosen=[item[1]for item in group]
            assert chosen==sorted(chosen)
            with Popen([norm.FFMPEG,'-v','error','-threads','2','-i',str(file),'-fps_mode','passthrough',
                        '-enc_time_base','1/6000','-f','rawvideo','-pix_fmt','yuv420p','-'],stdout=PIPE,stderr=DEVNULL) as dec:
                pos=0
                try:
                    for j in range(chosen[-1]+1):
                        raw=dec.stdout.read(total)
                        if len(raw)!=total:raise RuntimeError(('short read',file,j))
                        while pos<len(chosen) and chosen[pos]==j:
                            enc.stdin.write(raw)
                            count+=1
                            pos+=1
                finally:
                    dec.stdout.close()
                    dec.terminate()
        enc.stdin.close()
        if enc.wait()!=0 or count!=480:raise RuntimeError(('failed render',count))
