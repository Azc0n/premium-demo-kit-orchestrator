"""Frost the Android time badge following the animated car."""
import cv2 as cv
import numpy as np


def _smooth(x):
    a=np.clip(x,0.,1.)
    return a*a*(3.-2.*a)


def _glyphs(tile, left):
    # The thin reflection across the bumper is itself light, even through
    # the service material. Recover letter coverage against each scanline.
    luminance=tile[:,:,1].astype('f')
    base=np.percentile(luminance[:,12:686-left],18,axis=1).astype('f')[:,None]
    ink=np.clip((luminance-base-6.) / np.maximum(1.,244.-base),0.,1.)
    # To the right of the time the car graphic gives way to wallpaper.
    # Its two checks are white on both sides of that boundary.
    white=tile.min(2).astype('f')
    marks=np.clip((white-125.) / 115.,0.,1.)
    ink[:,688-left:]=marks[:,688-left:]
    # Thin Arabic descenders on the dark lip are dimmer than the
    # reflection. Only admit these when the background is also dark.
    active=(white>201)|((white>163)&(base<120.))
    active=cv.dilate(active.astype('u1'),np.ones((3,3),'u1'))
    return ink*active


class CarClock:
    def __init__(self, first, offset, lang):
        center=905+offset
        # The exposed bumper highlight steps down at the left edge of the
        # label. Its width depends on both the clock format and locale.
        band=first[center-6:center+1,550:646,1]
        left=550+int(np.argmax(band.max(0)<188))
        if not 553<=left<=625:
            raise ValueError(('Android sticker time material',left))
        self.left=left
        self.lang=lang
        template=first[center-17:center+17,left:737]
        self.ref=self.locator(template)
        self.ink=_glyphs(template,left)
        self.malay=MalayQuotes(first) if lang=='ms' and left==556 else None
        self.source_ink=self.ink
        if self.malay:
            self.ink=self.ink.copy()
            self.ink[:,:576-left]=0.
            self.ink[:,676-left:688-left]=0.
        y,x=np.indices(self.ink.shape,dtype='f')+.5
        w=self.ink.shape[1]
        dx=np.maximum(0,np.abs(x-.5*w)-(.5*w-17))
        self.mask=_smooth((17.-np.hypot(dx,y-17.)+.45)/1.25)

    def locator(self,rgb):
        return np.maximum(0.,rgb[:,625-self.left:729-self.left,1].astype('f')-201.)

    def paint(self,frame,i):
        if self.malay:self.malay.clean(frame,i)
        area=frame[:,self.left:737]
        # The loop scroll can leave just half a clock at the bottom.
        # Match the real glyphs, including those partial exposures.
        motion=np.pad(self.locator(area),((0,16),(0,0)))
        corr=cv.matchTemplate(motion,self.ref,cv.TM_CCOEFF_NORMED)
        score,top=float(corr.max()),int(corr.argmax())
        if score<.58:
            return
        y=top+17
        tile=area[top:top+34]
        ink=self.ink[:len(tile)]
        mask=self.mask[:len(tile)]
        layer=tile.astype('f')
        support=mask*(1.-self.source_ink[:len(tile)])**3
        source=np.dstack([layer*support[:,:,None],support])
        smooth=cv.GaussianBlur(source,(73,73),13.)
        glass=smooth[:,:,:3]/np.maximum(.01,smooth[:,:,3:])
        value=glass+(253.-glass)*ink[:,:,None]
        alpha=mask*_smooth((np.arange(top,top+len(tile),dtype='f')[:,None]-198.)/8.)
        tile[:]=np.rint(layer+(value-layer)*alpha[:,:,None]).clip(0,255).astype('u1')
        return y,score


class MalayQuotes:
    """The old MS pack displayed Android XML quotation delimiters literally.

    Only used on the wider, quoted native take. Track the two zoomed cards
    by their original clocks, leaving every digit and the adjacent checks
    in place. Two cards briefly coexist as the list wraps.
    """
    def __init__(self, first):
        self.rows={x:first[y-10:y+11,x-2:x+122,1].astype('f')
                   for x,y in ((481,326),(486,433),(587,510))}
        self.rows[541]=255.-self.rows[481]  # white on the dark video
        self.cards=[cv.resize(self.rows[481],(w,round(21*w/124.)),
                              interpolation=cv.INTER_CUBIC)
                    for w in range(124,139,2)]

    @staticmethod
    def clear(frame,x,y,scale=1.):
        row=frame[max(0,y-13):y-1]
        # The first digit begins 8px after the opening quote. Sample
        # clean paper on the inside of the trailing quote near the corner.
        row[:,x-2:x+7]=row[:,x-4:x-3]
        end=x+round(108*scale)
        row[:,end:x+round(120*scale)]=row[:,end-1:end]

    def clean(self,frame,i):
        # Align the status to the native name inset on the same glass.
        strip=frame[160:190]
        strip[:,213:307]=strip[:,221:315].copy()
        w=np.arange(1,25,dtype='f')[None,:,None]/25.
        strip[:,307:331]=np.rint((1.-w)*strip[:,306:307]+w*strip[:,331:332])
        for x,reference in self.rows.items():
            if x==541 and not 505<=i<=531:continue
            if x==481 and i<266:
                for y in (326,1117):
                    area=frame[y-21:y+26,464:683,1].astype('f')
                    def match(tile):
                        response=cv.matchTemplate(area,tile,cv.TM_CCOEFF_NORMED)
                        _,score,_,(u,v)=cv.minMaxLoc(response)
                        return score,u,v,tile.shape[1]/124.
                    score,u,v,scale=max(map(match,self.cards))
                    if score<.7:raise ValueError(('MS card clock',i,y,score))
                    self.clear(frame,466+u,y-21+v+round(10*scale),scale)
                continue
            track=frame[:,x-2:x+122,1].astype('f')
            corr=cv.matchTemplate(track,reference,cv.TM_CCOEFF_NORMED)
            peaks=(corr>.68)&(corr==cv.dilate(corr,np.ones((20,1),'u1')))
            for top in np.flatnonzero(peaks):
                self.clear(frame,x,top+10)
