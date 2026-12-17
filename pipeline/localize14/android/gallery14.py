"""Follow the mobile wallpaper controls at their own localized extents."""
import cv2 as cv,numpy as np
from functools import lru_cache
from layers import smooth,over
import wallpaper as glass, r8walls as native

@lru_cache(1)
def bubble(e):
    # Measure the entire green reply in the daylight view. Use its own
    # localized glyph coverage in both palettes, including edge antialias.
    ref=e.still(316)
    region=ref[611:860,23:773].astype('f')
    r,g,b=region.transpose(2,0,1)
    paper=np.uint8((g>227)&(g>b+20)&(g>r+14))
    contours=cv.findContours(paper,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    candidates=[c for c in contours if cv.contourArea(c)>4400 and cv.boundingRect(c)[3]>=46]
    if not candidates:return None
    mask=cv.drawContours(np.zeros_like(paper),[max(candidates,key=cv.contourArea)],0,255,-1)
    alpha=cv.GaussianBlur(mask.astype('f')/255,(3,3),.63)
    intensity=np.clip((254.-g)/253.,0.,1.)[...,None]
    night=np.float32([89.,120.,233.])
    return alpha,night+(255.-night)*intensity

def preview(e,i,f):
    if i>=347 and i<605:
        mask=bubble(e)
        if mask:
            alpha,layer=mask
            over(f[611:860,23:773],layer,alpha*smooth((i-346.)/3.))
        stamp=e.still(319)[:77]
        m=np.clip((250.-stamp.astype('f'))/166.,0.,1.)
        f[:77]=np.uint8(np.clip(f[:77]+225.*m*smooth((i-347)/4.),0.,255.))
    return f

def lift_gallery(edit, i):
    from wallpaper_presets import GALLERY, SETTLED
    from android_ink import protect
    frame = protect(edit.still(GALLERY).copy(), light=False)
    sheet = native.gallery(edit)
    progress = edit.wall.descent((i-GALLERY)/(SETTLED-GALLERY))
    y = round(1170.*progress)
    out = cv.convertScaleAbs(frame, alpha=1.-.11*(1.-progress))
    status = cv.addWeighted(out[:84], progress, sheet[:84], 1.-progress, 0.)
    out[y:] = sheet[:1170-y]
    out[y:min(y+84,1170)] = sheet[84:85]
    out[:84] = status
    return out


def live_header(edit, i, frame):
    # This AVD caches the green wallpaper tint above the header long
    # after the user has chosen a photo. Correct the wallpaper term only.
    # Keep each frame's actual bubbles, text and sticker in the gaps.
    from android_ink import protect
    amount = glass.amount(i)
    if amount:
        a, b, gaps, paper, portrait = glass.header_mattes(edit)
        area = frame[:200]
        y = np.arange(200, dtype='f')[:,None]
        cast = (1.-smooth((y-83.)/108.))*gaps*amount
        area[:] = np.uint8(np.clip(area + (b-a)*cast[...,None] + .5, 0., 255.))
        if 652 <= i <= 850:
            band = frame[110:200]
            keep = smooth((band.min(2).astype('f')-182.)/42.)*portrait
            mix = keep*(1.-gaps[110:200])*amount*smooth((850.-i)/8.)
            over(band, 255.*.862+paper*.138, mix)
    protect(frame, light=False)


def finish(e,i,f):
    """The chat after the preview: its own exposures up to the fade of the loop."""
    from wall_clock import REST_FRAMES
    clock=i-REST_FRAMES if i>=691+REST_FRAMES else min(i,691)
    live_header(e,clock,f)
    if clock>863:
        # The sticker and the wallpaper arrive at the opening frame on their
        # own clocks. Only the last trace of the photo still has to leave.
        src=e.still(0).copy()
        live_header(e,0,src)
        native.composite(f,src,native.ease((clock-863.)/6.))
    return f
