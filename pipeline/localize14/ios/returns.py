"""Navigation curves measured on the final English controls, applied to native localized surfaces."""
from locale_polish import sm
import numpy as np,cv2 as cv
BOTS=(0,2,36,76,170,270,364,448,518,576,622,658,688,710,728,742,750,756,764,768,772,774,776,776,778,778,778,779,779,780)
# Move the leading edge past the entire 49..77 px status line in a
# single display interval. A 72 px stop inverted the lowest four rows
# of the battery. Rejoin the same native motion at +12 frames.
CALL=(0,1,11,39,81,131,189,253,321,392,464,537,609,681,749,813,874,929,977,1020,1058,1089,1114,1134,1149,1159,1166,1169,1170)

def status_alpha(first):
    # Read the exact native glyphs on the neutral Settings screen. The
    # bottom of the island extends beyond the old 95 px status crop.
    values=first[:106].mean(2).astype('f')
    neutral=np.median(values[30:90,211:268])
    ink=cv.dilate(np.uint8(values < 170),np.ones((5,5),'u1'))
    return ink*np.clip((neutral-values-2.)/(neutral-4.),0.,1.)

def strip_status(f,alpha):
    # The complete battery and island must leave both moving surfaces.
    # Recover the obscured glass only inside the glyph footprints.
    clean=f.copy()
    ink=cv.dilate(np.uint8(alpha>.08),np.ones((7,7),'u1'))
    area=clean[:len(ink)]
    area[:]=cv.inpaint(area,ink,5,cv.INPAINT_NS)
    # During a horizontal slide the uncovered patch can be seen beside
    # the stationary icons. Match the softness of the surrounding glass.
    smooth=cv.GaussianBlur(area,(0,0),3.)
    weight=cv.GaussianBlur(ink.astype('f'),(0,0),3.)
    area[:]=cv.blendLinear(smooth,area,weight,1.-weight)
    return clean

def status(f,alpha):
    f[:len(alpha)]=np.rint(f[:len(alpha)]*(1.-alpha[...,None])).astype('u1')

def finish(seq,call):
    start=1115 if call else 417
    for i,f in enumerate(seq):
        if i==0:first=f.copy()
        if i<start-5:
            yield f;continue
        if i==start-5:
            earlier=f.copy()
            if call:
                main=earlier.copy();main[:96]=0
                # Keep the native light header intact. The moving call
                # panel never needs a second copy of its status glyphs.
                base=first
            else:
                glyphs=status_alpha(first)
                main=strip_status(earlier,glyphs)
                base=strip_status(first,glyphs)
        if i<start:
            if not call:yield earlier.copy()
            else:yield f
            continue
        if call:
            dy=CALL[min(i-start,len(CALL)-1)]
            if dy>=1170:
                yield first.copy();continue
            stage=base.copy()
            panel=stage[dy:]
            yy,xx=np.ogrid[:len(panel),:780]
            r=60.*sm(dy/140.)
            dist=np.hypot(np.maximum(0.,r-np.minimum(xx,779.-xx)),np.maximum(0.,r-yy))
            mask=np.float32(sm((r+.8-dist)/1.8)) if r>=1. else np.ones(dist.shape,'f')
            panel[:]=cv.blendLinear(main[:len(panel)],panel,mask,1.-mask)
            # Both status bars stay in screen coordinates. The exposed
            # part of the chat already contains its black clock, full
            # battery and the whole Dynamic Island. Restore the white
            # native symbols only where the black call still covers them.
            # Copy only the glyph band while it is fully inside the
            # panel, preserving the antialiased leading edge at dy.
            if dy < 44:
                stage[44:83,94:720]=earlier[44:83,94:720]
        else:
            x=BOTS[min(i-start,len(BOTS)-1)]
            if x>=780:
                yield first.copy();continue
            dx=round(.3*(780.-x));stage=base.copy()
            shade=(1.-.15*(1.-x/780.))
            if x:stage[:,:x]=cv.convertScaleAbs(base[:,dx:dx+x],alpha=shade)
            yy,xx=np.ogrid[:1170,:780-x]
            rad=69.*sm(x/171.)
            corners=np.hypot(np.maximum(0.,rad-xx),np.maximum(0.,rad-np.minimum(yy,1169.-yy)))
            mask=np.float32(sm((rad+1.-corners)/1.9)) if rad>=1 else np.ones(corners.shape,'f')
            layer=stage[:,x:]
            layer[:]=cv.blendLinear(main[:,:780-x],layer,mask,1.-mask)
            status(stage,glyphs)
        yield stage
