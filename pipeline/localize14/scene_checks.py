"""Measure small defects that can be missed by the whole-frame comparison."""
import numpy as np
import cv2 as cv

def upload_band(frame):
    # At the end of the scroll the blue whale sits alone above a white
    # reply. A second piece of a reply inside the moving whale was visible
    # for just one frame in English, and for longer in some translations.
    paper=np.min(frame,axis=2)>220
    regions=cv.connectedComponentsWithStats(np.uint8(paper))[2][1:]
    row=next((int(y) for x,y,w,h,n in regions if 360<y<872 and 282<w<696 and h>94),None)
    if row is None:raise ValueError('missing reply after upload')
    line=paper[row-103:row-2,118:508]
    return row,int(line.sum()),int(line.sum(axis=1).max())

def lower_edge(frame):
    return float(np.abs(np.diff(frame[585:609].astype('i2'),axis=0)).mean((1,2)).max())

def inspect(job,path):
    code,platform,name=job
    scene=platform,name
    spans={('iOS','emoji_status'):(483,504),('Android','more_upload'):(292,302),
           ('Android','last_seen'):(683,710),('Android','translations'):(247,266),
           ('Android','gifts'):(435,464)}
    # Android follows one scroll from the photograph to the last line.
    whole=platform=='Android'
    if name=='rich_formatting':spans[scene]=(306 if whole else 405,708)
    if scene not in spans:return {}
    first,last=spans[scene]
    movie=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    values=[]
    try:
        movie.set(cv.CAP_PROP_POS_FRAMES,first)
        for n in range(first,last+1):
            ok,f=movie.read()
            if not ok:raise ValueError(('missing frame',n))
            if name=='rich_formatting':
                # Track the interior of the moving document, away from
                # fixed controls. Wrapping changes the length of the scroll.
                gray=cv.cvtColor(f[:,61:717:9],cv.COLOR_BGR2GRAY)
                distance=0
                if values:
                    fit=cv.matchTemplate(gray[280:974],previous[380:913],cv.TM_CCOEFF_NORMED)
                    _,score,_,(_,row)=cv.minMaxLoc(fit)
                    step=100-row
                    # The lens over the new table covers part of the text.
                    least=.55 if whole and n<405 else .80
                    if score<least or not 0<=step<=30 or (step==0 and (320 if whole else 0)<n<655):
                        raise ValueError(('article scroll',n,step,score))
                    if whole and len(values)>1 and abs(step-(values[-1]-values[-2]))>2:
                        raise ValueError(('article scroll speed',n,step))
                    distance=values[-1]+step
                values.append(distance)
                previous=gray
            elif name=='more_upload':
                row,white,width=upload_band(f)
                if width>74 or white>1000:
                    raise ValueError(('second reply inside sticker',n,row,white,width))
                if values and row>values[-1][0]+1:
                    raise ValueError(('reply moves back',n,row))
                values.append((row,white,width))
            elif name=='emoji_status':
                seam=lower_edge(f)
                if seam>=1.65:raise ValueError(('edge under timer preview',n,seam))
                values.append(seam)
            elif name=='gifts':
                # Review 16 keeps the details and OK button visible without
                # the old charcoal upgrade notification over the sheet.
                covered=float((f[893:1022,100:681].max(2)<131).mean())
                if covered>.22:
                    raise ValueError(('unexpected gift notification',n,covered))
                values.append(covered)
            elif name=='translations':
                from android.channel_push import wall,POSITIONS,ONSET
                dx=abs(wall(f[:,:,::-1])-POSITIONS[n-ONSET])
                if dx>5:raise ValueError(('notification transition',n,dx))
                values.append(dx)
            else:
                from android.privacy_slide import edge,CHAT
                dx=abs(edge(f[:,:,::-1])-CHAT[n-first])
                if dx>4:raise ValueError(('privacy transition',n,dx))
                values.append(dx)
    finally:movie.release()
    if name=='rich_formatting':
        return dict(first=first,last=last,scroll=values)
    return dict(first=first,last=last,peak=np.max(values,axis=0).tolist())


def article_deviation(local,english):
    a,b=(np.asarray(g['scroll'],dtype=float) for g in (local,english))
    if a.shape!=b.shape or min(a[-1],b[-1])<500:raise ValueError('incomplete article scroll')
    return float(np.max(np.abs(a/a[-1]-b/b[-1])))
