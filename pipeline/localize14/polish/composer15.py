"""Align a short pause between two native Android typing expansions."""
import cv2 as cv
import numpy as np


def top(frame):
    # The toolbar is the only near-white row in the lower viewport.
    rows=(frame[680:860,121:631].min(2)>216).sum(1)>373
    if not np.any(rows):return None
    return int(np.argmax(rows))+680


def corrections(take):
    # Only bridge a two-step plateau bounded by fast upward movements,
    # never the rest at the end of a shorter two-line draft.
    row={i:top(f)for i,f in enumerate(take.stream(1061,1071),1061)}
    for i in range(1063,1069):
        step=[row[j-1]-row[j]for j in range(i-1,i+3)
              if row[j-1] is not None and row[j] is not None]
        if len(step)!=4:continue
        if min(step[0],step[-1])>=7 and min(step[1:3])>=0 and max(step[1:3])<=2:
            return {i+j:y for j,y in enumerate((1,3,5,0,-5,-3,-1),-3)if y}
    return {}


def adjust(f,amount):
    # Keep each real exposure of the draft. Translate the content by whole
    # pixels within the editor's vertical padding, not the keyboard or keys.
    first=top(f)
    if first is None or not 714<=first<=807:
        raise ValueError(('Unexpected composer edge',first))
    y0=199
    box=f[y0:888]
    h,w=box.shape[:2]
    yy,xx=np.ogrid[y0:888,:w]
    # Surround bright message and cake silhouettes, including the tails and
    # text. Leave the wallpaper undisturbed beyond their feathered margins.
    fg=np.uint8(box.min(2)>168)
    blobs=cv.morphologyEx(fg,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(13,13)))
    contours,_=cv.findContours(blobs,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    fg[:]=0
    cv.drawContours(fg,[c for c in contours if cv.contourArea(c)>400],-1,1,cv.FILLED)
    fg=cv.dilate(fg,cv.getStructuringElement(cv.MORPH_ELLIPSE,(25,25)))
    factor=cv.GaussianBlur(fg.astype('f'),(19,19),3.2)
    factor*=np.clip((yy-201.)/33.,0.,1.)
    # The whole text block and top lip travel as one. The bottom corners,
    # smile control and send button stay at their true native positions.
    central=np.clip(np.minimum(xx-82.,681.-xx)/15.,0.,1.)
    sides=np.clip((811.-yy)/max(8.,min(34.,809.-first)),0.,1.)
    factor*=np.maximum(central,sides)*np.clip((885.-yy)/16.,0.,1.)
    gridY=np.broadcast_to(yy-y0,box.shape[:2]).astype('f')-amount*factor
    gridX=np.broadcast_to(xx,box.shape[:2]).astype('f')
    box[:]=cv.remap(box,gridX,gridY,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    return f
