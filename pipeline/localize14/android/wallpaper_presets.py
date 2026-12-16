"""Wallpaper preview taps measured in the captured Android carousel."""
import cv2 as cv
import numpy as np

PRESETS = ((140, '💜'), (178, '🏠'))
GALLERY = 216
PHOTO = 281
SETTLED = 245
TOP = 717


def _locate(frame, purple):
    # Only the selected item has an accent border around the entire card.
    b,g,r = frame[790:1030].astype('i2').transpose(2,0,1)
    colour = (b > 202) & (b - g > 66) & (b - r > 71)
    if purple:
        colour &= (r > 69)
    else:
        colour &= (r < 64)
    boxes = cv.connectedComponentsWithStats(colour.astype('u1'))[2][1:]
    cards = [(x + w//2, 790 + y + h//2) for x,y,w,h,n in boxes
             if 125 <= w <= 161 and 182 <= h <= 215 and n > 950]
    if len(cards) != 1:
        raise ValueError(('Wallpaper preview border', purple, cards, boxes.tolist()[:5]))
    return tuple(map(int, cards[0]))


def _neighbour(image, template):
    # Match the native card interior, excluding its selection stroke.
    score = cv.matchTemplate(image[812:1020], template, cv.TM_CCOEFF_NORMED)
    _,best,_,(x,y) = cv.minMaxLoc(score)
    if best < .83:
        raise ValueError(('Wallpaper tile is not in view',best))
    return x + template.shape[1]//2, y + 812 + template.shape[0]//2


def centres(first, second):
    x1,y1 = _locate(first, False)
    x2,y2 = _locate(second, True)
    def body(img,x,y):
        return img[y-85:y+85,x-55:x+55]
    return _neighbour(first,body(second,x2,y2)), _neighbour(second,body(first,x1,y1))


def taps(e):
    choices = [line for line in e.parts if line.get('event') == 'selectTheme']
    if [line['emoticon'] for line in choices if line.get('ok')] != [emoji for _,emoji in PRESETS]:
        raise ValueError(('Missing native wallpaper selection', e.code, choices))
    if len(e.taps)!=6 or round(e.taps[2]['t']*60)!=GALLERY or round(e.taps[3]['t']*60)!=PHOTO:
        raise ValueError(('Incorrect native wallpaper timeline', e.code, e.taps))
    cap = cv.VideoCapture(str(e.render), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS,1])
    try:
        def sample(i):
            cap.set(cv.CAP_PROP_POS_FRAMES,i)
            ok,im = cap.read()
            if not ok: raise ValueError(('Missing wallpaper frame',i))
            return im
        positions = centres(sample(213),sample(175))
    finally:
        cap.release()
    scale = 780./402.
    e.taps[2:2] = [dict(t=i/60.,x=x/scale,y=y/scale,kind='tap')
                   for (i,_),(x,y) in zip(PRESETS,positions)]
    # The custom compact gallery shows the exact shot 40 px higher.
    e.taps[5].update(x=390./scale, y=673./scale)
    from wall_clock import CLOCK
    for tap in e.taps:
        tap['t'] = CLOCK['Android'][round(60*tap['t'])]/60.
    e.note += ' Carousel centres '+str(positions)+'.'


def enter(e,i,f):
    # Native preview data arrives asynchronously. Bring in the loaded
    # sheet from this same capture, on a smooth curve over the live chat.
    if i<98 or i>153: return f
    loaded = e.still(213)
    if i>=140:
        # The native first crossfade is still loading at press time.
        # Synchronize the incoming Apply button with the outgoing label.
        t = min(1., max(0., (i-140.)/6.))
        f[1036:] = cv.addWeighted(loaded[1036:],1.-t,f[1036:],t,0.)
        return f
    offset = round((1170-TOP)*e.wall.descent((i-98.)/23.))
    y = TOP + offset
    if y>=1170: return f
    # Retain real-time chat above the sheet. Fill only pixels where the
    # AVD's loading placeholders reached the viewport ahead of the curve.
    if offset:
        seam = min(y+48,1170)
        f[TOP:seam] = e.still(98)[TOP:seam]
    h=1170-y
    f[y:] = loaded[TOP:TOP+h]
    if offset:
        yy,xx = np.ogrid[:min(h,48),:780]
        mask = np.clip(48.-np.hypot(np.maximum(0,47.-yy), np.maximum(0,np.abs(xx-389.5)-342.)),0.,1.)
        row = f[y:y+len(mask)]
        back = e.still(98)[y:y+len(mask)]
        row[:] = np.uint8(.5+back+(row.astype('f')-back)*mask[...,None])
    return f
