"""Delivery checks on decoded motion, MP4 presentation times and the actual tap pixels."""
from pathlib import Path
import struct
import numpy as np
import cv2 as cv

def reversal(frames):
    """Find A-B-A-B runs, even in movies with perfect 60 Hz presentation times."""
    frames=frames.astype('i2')
    step=np.abs(np.diff(frames,axis=0)).mean((1,2))
    back=np.abs(frames[2:]-frames[:-2]).mean((1,2))
    bounce=(np.minimum(step[:-1],step[1:])-3*back).clip(0)
    run=np.minimum.reduce((bounce[:-2],bounce[1:-1],bounce[2:]))
    return {'single':[int(bounce.argmax())+1,float(bounce.max())],
            'run':[int(run.argmax())+1,float(run.max())]}

def box(buf, tag):
    pos=0
    while pos+8<=len(buf):
        length,kind=struct.unpack_from('>I4s',buf,pos)
        skip=8
        if length==1:
            length=struct.unpack_from('>Q',buf,pos+8)[0];skip=16
        elif not length:length=len(buf)-pos
        if length<skip or pos+length>len(buf):raise ValueError('broken atom bounds')
        if kind==tag:return buf[pos+skip:pos+length]
        pos+=length
    raise KeyError(tag)

def timeline(path,n):
    # A container with 60 fps metadata can still have irregular timestamps.
    # Check display order as the H.264 encoder can reorder B frames.
    with path.open('rb') as fh:
        while True:
            block=fh.read(8)
            if len(block)!=8:raise ValueError('missing moov')
            length,kind=struct.unpack('>I4s',block)
            skip=8
            if length==1:length=struct.unpack('>Q',fh.read(8))[0];skip=16
            if length<skip:raise ValueError('invalid atom')
            if kind==b'moov':
                moov=fh.read(length-skip);break
            fh.seek(length-skip,1)
    mdia=box(box(moov,b'trak'),b'mdia')
    mdhd=box(mdia,b'mdhd')
    scale=struct.unpack_from('>I',mdhd,20 if mdhd[0] else 12)[0]
    stbl=box(box(mdia,b'minf'),b'stbl')
    def expand(tag):
        a=box(stbl,tag)
        values=np.frombuffer(a[8:],dtype='>i4' if a[0]==1 else '>u4').reshape(-1,2)
        if values[:,0].sum()!=n:raise ValueError('wrong sample count')
        return np.repeat(values[:,1].astype('i8'),values[:,0].astype('i8'))
    delta=expand(b'stts')
    t=delta.cumsum()-delta
    try:t+=expand(b'ctts')
    except KeyError:pass
    return bool(scale and np.all(np.diff(np.sort(t))*60==scale) and int(delta.sum())*60==scale*n)

def tap_pixels(v,center=(390,731)):
    # On a white chat list, median blue excess by radius has one connected
    # band per tap. A faint second, embedded ring is visible in the radial
    # profile even before it becomes prominent against the letters.
    x,y=center
    v.set(1,168)
    yy,xx=np.ogrid[-161:162,-161:162]
    radius=np.hypot(xx,yy).round().astype('i')
    valid=radius<160
    bins=radius[valid]
    for i in range(168,184):
        ok,f=v.read()
        if not ok:return 'short tap'
        b,g,r=cv.split(f[y-161:y+162,x-161:x+162])
        # Ignore logos, emoji and text, retain the white paper and blue overlay.
        paper=((b>244)&(g>199)&(r>174))[valid]
        denom=np.bincount(bins[paper],minlength=160)
        excess=np.clip(b.astype('i2')-r,0,80)[valid]
        profile=np.bincount(bins[paper],excess[paper],minlength=160)/np.maximum(1,denom)
        smooth=np.convolve(profile,[.2,.6,.2],mode='same')
        active=np.flatnonzero((smooth>7.5)&(np.arange(160)>12))
        if active.size<3:return 'missing tap at '+str(i)
        bands=np.split(active,np.flatnonzero(np.diff(active)>3)+1)
        if sum(len(q)>=4 for q in bands)>1:return 'two tap bands at '+str(i)
    return None

def measure(path):
    with np.load(path) as data:
        a=data['frames'].astype('i2')
        delta=np.abs(a[1:]-a[:-1])
        return str(data['sha256']),np.r_[0,delta.mean((1,2))]

def stops(m,ref):
    active=(m>.2)
    moving=np.flatnonzero(active)
    breaks=[]
    # Count interior stalls in a moving shot. A cut, slow settle, intentional
    # static UI, or held English shot must not count as a capture failure.
    for i,j in zip(moving[:-1],moving[1:]):
        if not 1<j-i<=13 or min(m[i],m[j])<=.5:continue
        if (m[i+1:j]>.09).any() or (ref[i:j+1]>.11).mean()<.70:continue
        if min(active[max(0,i-4):i+1].sum(),active[j:j+5].sum())<4:continue
        breaks.append([int(i)+1,int(j)-int(i)-1])
    def count(mask):return np.convolve(mask.astype('i'),np.ones(18,'i'),'valid')
    # Search for slower bursts where every second frame repeats. Allow a
    # different onset in the localized take and exclude still title cards.
    hot=count(ref>.19)
    cold=count(m<.044)
    live=count(m>.17)
    score=np.where((hot>=16)&(live>=6),cold,0)
    i=int(score.argmax())
    return dict(breaks=breaks,burst=[i,int(score[i])],missing=sum(n for _,n in breaks))

def flags(data):
    result=[]
    if any(n>=2 for _,n in data['breaks']) or data['missing']>=4:result.append('stalls')
    if data['burst'][1]>=7:result.append('cadence')
    if any(j-i<=5 for (i,_),(j,_) in zip(data['breaks'],data['breaks'][1:])):result.append('cluster')
    return result
