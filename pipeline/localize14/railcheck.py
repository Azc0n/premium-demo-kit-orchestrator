"""Look for persistent horizontal scroll indicators added by localization.

Keep the full vertical sampling of the decoder's luma plane. Underscores,
bubble borders and progress controls may also produce lines, so the report
lists extra tracks for visual inspection and keeps their frame intervals.
"""
import cv2 as cv
import numpy as np

VERTICAL=np.ones((13,1),'u1')
HORIZONTAL=np.ones((1,13),'u1')

def lines(luma):
    band=luma[:,::10].copy()
    contrast=cv.morphologyEx(band,cv.MORPH_BLACKHAT,VERTICAL)
    flat=cv.morphologyEx(contrast,cv.MORPH_OPEN,HORIZONTAL)
    if cv.minMaxLoc(flat)[1]<15:return
    mask=cv.threshold(flat,14,255,cv.THRESH_BINARY)[1]
    for contour in cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
        x,y,w,h=cv.boundingRect(contour)
        if not 3<=h<=11 or w<17:continue
        part=band[y+1:y+h-1,x+1:x+w-1]
        level,spread=cv.meanStdDev(part)
        if not (32<=level[0,0]<=208 and spread[0,0]<19):continue
        if cv.countNonZero(mask[y:y+h,x:x+w])<w*h*.77:continue
        yield x*10,y,w*10,h,round(level[0,0])

class Rails:
    def __init__(self):
        from mask_edges import MaskEdges
        self.boundaries=MaskEdges()
        self.tracks=[]
        self.active=[]

    def observe(self,i,luma):
        self.boundaries.observe(luma)
        self.active=[t for t in self.active if i-t[1]<=2]
        for x,y,w,h,level in lines(luma):
            prev=next((t for t in self.active if abs(t[3]-y)<=2 and abs(t[4]-w)<=40 and t[1]!=i),None)
            if prev is None:
                track=[i,i,x,y,w,h,level,1]
                self.active.append(track)
                self.tracks.append(track)
            else:
                prev[1]=i
                prev[7]+=1

    def report(self):
        return [t for t in self.tracks if t[7]>=5]

def added(local,english):
    for row in local:
        start,end,x,y,w,h,level,count=row
        if any(a<=end+14 and b>=start-14 and abs(Y-y)<=52 and abs(H-h)<=4
               for a,b,X,Y,W,H,L,C in english):continue
        yield row
