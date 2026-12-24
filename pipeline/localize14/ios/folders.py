"""Apply the Review 13 folder choreography to the app's localized glyphs and pill coordinates."""
import cv2 as cv,numpy as np,json
RATIO=780./1206
SPRING=np.float32([0,.009,.049,.138,.277,.462,.654,.814,.929,.989,1.,.975,.933,.891,.856,.834,.821,.805,.77,.694,.578,.432,.276,.144,.046,-.01,-.025,-.019,-.009,-.002,0,0])
def ramp(x):
    x=max(0.,min(1.,x));return x*x*(3.-2*x)
def pulse(t):
    if not 0<t<30:return 0.
    a=int(t);return SPRING[a]+(SPRING[a+1]-SPRING[a])*(t-a)
def rect(p):
    return tuple(round(v*RATIO) for v in p['px'])
def expand(layer,x,y,s,dx):
    m=np.float32([[s,0,(1-s)*(x-.5)+dx],[0,s,(1-s)*(y-.5)]])
    return cv.warpAffine(layer,m,layer.shape[1::-1],flags=cv.INTER_CUBIC)
def spotlight(seq,root):
    info=next(json.loads(x.split(' ',1)[1])['folderTags'] for x in (root/'autopilot.log').read_text().splitlines() if x.startswith('folderTagsGeometry '))
    yield from highlight(seq,info,live_tail=False)

def highlight(seq,info,*,live_tail):
    names={v['title']:i for i,v in enumerate(info['tabs'][1:5])}
    def slot(name,t):return t-31-27*names.get(name,1000)
    src=iter(seq);first=next(src)
    y0,y1=230,302
    strip=first[y0:y1].copy()
    labels=[]
    for k in info['tabs'][1:5]:
        x,y,w,h=rect(k);y-=y0
        if x<0 or x>=780 or y<0:continue
        glyphs=strip[y:y+h,x:x+w]
        if not glyphs.size:continue
        lum=cv.cvtColor(glyphs,cv.COLOR_RGB2GRAY).astype('f')
        median=np.percentile(glyphs.reshape(-1,3),90,axis=0)
        dark=np.percentile(glyphs.reshape(-1,3),.5,axis=0)
        opacity=np.clip((median.mean()-lum)/max(12.,median.mean()-dark.mean()),0,1)
        opacity[opacity<.047]=0
        mask=np.zeros(strip.shape[:2],'f')
        mask[y:y+h,x:x+w]=opacity
        glyphs[opacity>0]=median
        bright=np.float32([int(k['colour'][j:j+2],16) for j in [1,3,5]])
        labels.append((k['title'],x+w*.5,y+h*.5,dark,bright,mask))
    lines={}
    for k in info['pills']:
        x,y,w,h=rect(k)
        if y<320 or y>1150 or x>770:continue
        lines.setdefault(y,[]).append((k['title'],x,w,h))
    rows=[]
    for top,parts in lines.items():
        parts.sort(key=lambda p:p[1])
        _,x,w,h=parts[0]
        l=max(0,x-12);r=min(780,parts[-1][1]+parts[-1][2]+98)
        y0row=top-11;y1row=min(1170,top+h+12)
        plate=first[y0row:y1row,l:r].copy();items=[]
        for name,x,w,h in parts:
            key=np.s_[9:h+13,max(0,x-l-2):x-l+w+2]
            color=np.zeros_like(plate)
            color[key]=255-plate[key];plate[key]=255
            items.append((name,x-l,11+h*.5,w,color))
        rows.append((y0row,y1row,l,r,plate,items))
    yield first.copy()
    for i,f in enumerate(src,1):
        if i>=182:
            yield f if live_tail else rest.copy()
            continue
        if i==181 and not live_tail:
            rest=f.copy()
        d=ramp((i-2)/27.)*ramp((179-i)/27.)
        if not d:yield f;continue
        k=1.-.70*d
        frame=f.copy();frame[105:]=cv.convertScaleAbs(f[105:],alpha=k,beta=255*(1-k))
        stage=255-(255-strip.astype('f'))*k
        for name,x,y,dark,bright,mask in labels:
            t=slot(name,i);p=pulse(t)
            ink=expand(mask,x,y,1+.287*p,2.91*p if names[name]==0 else 0.) if p else mask
            base=255-(255-dark)*(1.-.49*d)
            tone=base+(bright-base)*ramp(min((t+.25)/10,(26-t)/10))
            stage+=(tone-stage)*np.clip(ink[...,None],0,1)
        frame[y0:y1]=np.uint8(np.clip(stage+.5,0,255))
        for top,bottom,l,r,plate,cells in rows:
            line=cv.convertScaleAbs(plate,alpha=k,beta=255*(1-k));dx=0.
            for name,x,y,w,cell in cells:
                z=1+.315*pulse(slot(name,i-1.35))
                colored=expand(cell,x,y,z,dx) if abs(z-1.)+abs(dx)>.0001 else cell
                cv.subtract(line,colored,line)
                dx+=(w+3.23)*(z-1)
            frame[top:bottom,l:r]=line
        yield frame
