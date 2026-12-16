#!/usr/bin/env python3
"""iOS 13.5.1. Preserve the actual subscriber panel geometry and original message layers."""
from pathlib import Path
from functools import lru_cache
import importlib.util
import sys
import numpy as np
import cv2 as cv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('ios10', ROOT / 'pipeline/review10/ios/bottom.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
# Each render subprocess needs this file as its entry point.
base.__file__ = __file__
base.WORK = ROOT / '.local/create11/ios'
base.DEST = ROOT / '.local/create11/final/iOS'
W, H, FOOT = base.W, base.H, base.FOOT
channel10, upload10, composer10 = base.channel, base.upload, base.composer


def ease(t):
    a = np.clip(t, 0., 1.).astype('f')
    return a*a*(3.-2.*a)


def smooth(t):
    a = min(max(t, 0.), 1.)
    return a*a*(3.-2.*a)


def mix(a, b, weight):
    k = np.asarray(np.broadcast_to(weight, a.shape[:2]), dtype='f', order='C')
    return cv.blendLinear(a, b, k, 1.-k)


@lru_cache(1)
def plate(e):
    # Both items are .panel in ChatChannelSubscriberInputPanelNode.
    # GlassControlPanelComponent centers the keepWide item, 165 pt × 40 pt.
    # Sample a clean glass surface under the magnifier. The poll behind Mute
    # in this take brightens just that lens. Transfer the difference in the
    # local wallpaper to the same material, keeping native edge highlights,
    # glyphs, lens outline and original character spacing at capture scale.
    y, x = np.ogrid[1640:H+FOOT, :W]
    native = e.still(218)[1640:H]
    ref = np.vstack((native, e.canvas[-FOOT:]))
    ref[:, 953:1140] = ref[:, 1013:1200].copy()
    # Original 355…849 px and 1062…1181 px, latter shifted in by 20 pt.
    mute = np.hypot(np.maximum(np.abs(x-601.5)-187.5, 0.), y-1724.5)
    search = np.hypot(x-1061.5, y-1724.5)
    d = np.minimum(mute, search)
    alpha = ease((62.8-d)/2.)
    shade = 1. - .077*np.exp(-np.square(np.maximum(0., d-60.)/16.))
    wall = e.canvas[112+1640:]
    soft = cv.GaussianBlur(wall, (101,101), 23).astype('f')
    clean = np.median(ref[65:113,1094:1102], axis=(0,1))
    desired = clean + .77*(soft-soft[87,1061])
    # Calibrate the diffuse term across Mute from its two clear strips.
    strip = np.median(ref[41:54,413:791], axis=0)
    strip = cv.GaussianBlur(strip[None].astype('f'), (51,1), 12.)[0]
    original = strip[np.clip(x-413, 0, len(strip)-1)]
    glyph = ease((ref.min(2)-6.)/np.maximum(20., original.min(2)-6.))
    lift = (desired-original)*glyph[..., None]
    restore = ease((61.-mute)/3.)[..., None]
    ref = np.uint8(np.clip(np.rint(ref + restore*lift), 0, 255))
    return ref, alpha, shade.astype('f')[...,None]


@lru_cache(1)
def blank_controls(e):
    # Defer compositing until the last row is behind the buttons.
    return e.paper[1640:], np.zeros((H-1640,1),'f'), 1.


def continuation(e, index, travel, shift, start, end):
    # The native toolbar occludes upcoming cells. Register the same content
    # from its nearest unobscured exposure to the subpixel scroll position.
    # Strip the donor wallpaper first. Its fine pattern should stay fixed.
    offsets = e.timeline.offsets
    delta = offsets.get(index, (0.,0.))[0]-travel+shift
    if not hasattr(e, 'ribbon'):
        e.ribbon = {}
    if index not in e.ribbon:
        top = max(0, min(1490, int(start-delta-10.)))
        src = e.still(index)[top:1656]
        wall = e.paper[top:1656]
        raw = cv.absdiff(src, wall).max(2)
        matte = cv.morphologyEx(np.uint8(raw > 17), cv.MORPH_CLOSE, np.ones((7,7),'u1'))
        shapes, _ = cv.findContours(matte, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
        cv.drawContours(matte, shapes, -1, 1, cv.FILLED)
        mask = cv.GaussianBlur(cv.dilate(matte,np.ones((3,3),'u1')).astype('f'), (5,5), 1.)
        e.ribbon[index] = top, src, mask
    top, src, mask = e.ribbon[index]
    mat = np.float32([[1.,0.,0.], [0.,1.,top+delta-start]])
    layer = cv.warpAffine(src, mat, (W,end-start), flags=cv.INTER_CUBIC)
    mask = cv.warpAffine(mask, mat, (W,end-start))
    return mix(layer, e.canvas[112+start:112+end], mask)


def rolling(e, i, raw, out):
    pos, correction = e.timeline.offsets[i]
    travel = pos-correction
    shift = 106.*(1.-smooth((i-43)/35.)+smooth((i-239)/28.))
    if i >= 230:
        shift -= 61.*smooth((258.-i)/20.)
    # Select a recorded exposure that includes the full lower strip.
    first = i <= 106
    start, end = 1460, 1832
    y = np.arange(start,end,dtype='f')[:,None]
    wall = e.canvas[112+start:112+end]
    if first:
        k = next((j for j in range(max(i, 55), 107)
                  if e.timeline.offsets[j][0]-travel+shift >= 240.), 106)
        if 77 <= i <= 80:
            k = 81
        if i >= 81:
            k = 106
    else:
        k = next((j for j in range(i, 274)
                  if e.timeline.offsets[j][0]-travel+shift >= 240.), 273)
    upcoming = continuation(e,k,travel,shift,start,end)
    # For the last ad at rest and while approaching it, the following row
    # belongs off screen. Preserve the complete sponsored card to its tail.
    if first and i >= 84:
        bottom = 4040.-travel
        upcoming = mix(wall, upcoming, ease((y-bottom-3.)/10.))
    # Use actual in-message video frames during playback. Blend to the
    # continuation only where controls have obscured the native content.
    ready = out[start-FOOT:end-FOOT]
    plain = np.vstack((raw[start:1630],wall[1630-start:]))
    if first and i <= 78:
        # The movie, sticker and toolbar have different clocks. Preserve
        # game motion until the caption's straight boundary, and use one
        # scroll registration for each entire line of the text.
        movie_end = (1530. if i < 63 else 2713.) - travel + shift
        visible = ease((movie_end-y+2.)/4.) if (i < 56 or 64 <= i <= 73) else 0.
        if 75 <= i <= 78:
            visible = ease((1622.-y)/55.)
        if i <= 56 or 63 <= i <= 73:
            # Use the original footage even on a partly visible frame.
            upper = raw[:1642]
            support = np.float32([[1.,0.,0.],[0.,1.,shift-start]])
            live = cv.warpAffine(upper,support,(W,end-start),flags=cv.INTER_CUBIC)
            paper = cv.warpAffine(e.paper[:1642],support,(W,end-start),flags=cv.INTER_CUBIC)
            mask = cv.absdiff(live,paper).max(2)
            keep = ease((mask-9.)/12.)
            keep = cv.dilate(keep,np.ones((5,5),'u1'))
            independent = mix(live,wall,keep)
            fade = ease((1632.+shift-y)/95.)
            upcoming = mix(independent,upcoming,visible*fade)
        else:
            upcoming = mix(plain,upcoming,visible)
    if first and 79 <= i <= 80:
        upcoming = mix(plain, upcoming, ease((1630.-y)/48.))
    if first and 81 <= i <= 88:
        # The visible part of the live sticker is now entirely above
        # the toolbar. The sponsored message has its own native fade.
        gap = 3612.-travel
        next_row = ease((y-gap)/10.)
        sticker = mix(plain, wall, ease((1630.-y)/8.))
        upcoming = mix(upcoming,sticker,next_row*smooth((i-81.)/5.))
    if first and 79 <= i <= 81:
        # Through the two bottom-most positions the share circle is
        # behind the native material. Sample the complete button from
        # its next exposure, aligned to the same scroll position.
        next_button = continuation(e,82,travel,shift,start,end)
        x = np.arange(W,dtype='f')[None,:]
        mask = ease((x-620.)/25.)*ease((773.-x)/25.)
        upcoming = mix(next_button,upcoming,mask*ease((3606.-travel-y)/12.))
    if not first and i >= 256:
        # The continuous movie re-enters from behind the lens. Register
        # the captured lower rows with the same exposed movie frame.
        support = np.float32([[1.,0.,0.],[0.,1.,shift-start]])
        live = cv.warpAffine(raw[:1642],support,(W,end-start),flags=cv.INTER_CUBIC)
        keep = ease((1631.+shift-y)/65.)
        upcoming = mix(live,upcoming,keep)
        upcoming = mix(ready, upcoming, ease((1560.-y)/86.))
    # A single C1 falloff carries the scroll *behind* the toolbar. Let
    # the message enter from beyond Mute instead of ending in a sharp line
    # at the top of the control. Preserve the whole ad once it has settled.
    reveal = ease((end-y)/293.)
    if first and i >= 86:
        reveal += (1.-reveal)*smooth((i-86.)/10.)
    opacity = smooth((i-36.)/12.)*smooth((104.-i)/6.) if first else smooth((i-230.)/8.)
    if not first and i >= 257:
        # Keep the bottom corners on the movie as it reaches its rest pose.
        # Do not let a second rectangular crop trail those corners.
        x = np.arange(W,dtype='f')[None,:]
        bottom = 3104.+shift-travel
        d = np.hypot(np.maximum(0.,np.abs(x-524.5)-451.7), np.maximum(0.,y-bottom+41.))
        edge = ease((d-39.2)/2.)*ease((y-bottom+41.)/11.)
        clip = mix(np.full_like(upcoming,251),upcoming,edge)
        clip = mix(wall, clip, ease((d-42.)/2.))
        upcoming = mix(clip,upcoming,ease((y-bottom+49.)/6.))
        reveal += (1.-reveal)*smooth((i-261.)/8.)
    join = ease((y-start)/36.)
    ready[:] = mix(mix(upcoming,wall,reveal), ready, opacity*join)


def channel(e,i,frame):
    raw = frame.copy() if 37 <= i <= 103 or 231 <= i <= 272 else None
    out = channel10(e,i,frame)
    if raw is not None:
        rolling(e,i,raw,out)
    # At the start of the ad dismissal the following poll is still
    # offscreen. A thin strip briefly leaks through just above the old
    # toolbar. Restore the continuous, stationary wallpaper in that gap.
    if 128 <= i <= 134:
        y = np.arange(1590,1663,dtype='f')[:,None]
        strip = out[1590-FOOT:1663-FOOT]
        paper = e.canvas[112+1590:112+1663]
        strip[:] = mix(paper, strip, ease((y-1590.)/16.)*ease((1663.-y)/12.))
    ref, alpha, shade = plate(e)
    row = out[1640-FOOT:]
    under = e.canvas[112+1640:]
    # Native glass responds slightly to the passing content; avoid
    # introducing any full-width blur or a duplicate of an obscured row.
    small = cv.resize(row.astype('f')-under,(121,23),interpolation=cv.INTER_AREA)
    soft = cv.resize(cv.GaussianBlur(small,(15,15),3.3), (W,len(row)))
    ink = ease((ref.min(2)-10.)/100.)
    glass = np.uint8(np.clip(np.rint(ref+.19*soft*ink[...,None]), 0., 255.))
    row[:] = mix(glass, np.rint(row*shade).astype('u1'), alpha)
    return out


def bubble(img):
    # In the native light palette each neutral glyph sits over #e0fec7.
    # Separate that fill from its green accent ink using two colour axes.
    # The second axis goes to zero on antialiased black body text.
    # Preserve the actual timestamp, checkmarks, icon and party popper.
    rgb = img.astype('f')
    r,g,b = rgb.transpose(2,0,1)
    chroma = np.minimum(g-r, g-b)
    alpha = ease((chroma-1.)/20.)
    weight = np.clip((g-r-30./254.*g)/115., 0., 1.)
    accent = np.float32([52.,152.,220.])
    tint = np.float32([214.,236.,255.])
    coverage = np.clip((254.-g)/84., 0., 1.) * ease((weight-.04)/.50)
    # Normalize luma for the paper, the muted secondary line and blue type
    # separately. Preserve the edges already antialiased by the client.
    neutral = np.clip(g/254.,0.,1.)
    field = neutral[...,None]*tint
    ink = accent*(.92+.08*ease((g-160.)/27.))[...,None]
    muted = ease((r-80.)/42.)*ease((203.-g)/19.)
    ink += (np.float32([89.,131.,166.])-ink)*muted[...,None]
    # Icon has much higher luminance and chroma than secondary text.
    coverage = np.maximum(coverage,ease((weight-.16)/.56))
    changed = np.uint8(np.clip(np.rint(field+(ink-field)*coverage[...,None]),0.,255.))
    img[:] = mix(changed,img,alpha)


def upload(e,i,frame):
    if 272 <= i <= 365:
        y = 1040 if i < 287 else 1175
        x = 60 if i < 287 else 392
        bubble(frame[y:1665,x:])
    return upload10(e,i,frame)


def composer(e,i,f):
    if 357 <= i <= 388:
        pos, dy = e.timeline.offsets.get(i,(0.,0.))
        travel = dy-pos
        top = base.field_top(i)
        # The chat is returning to the earlier movie. Release each passing
        # bubble with its own avatar before it can hit the composer. The
        # destination movie remains opaque down to its actual rounded edge.
        y,x = np.ogrid[1060:top,:W]
        row = y-travel
        # The last visible movie has its lower tangent at -30. The quote
        # and its avatar have fully exited by the time it reaches that point.
        moving = ease((row+24.)/16.)
        # The pinned photo at the end of the movie is unaffected.
        moving = moving * (1.-ease((143.-x)/17.)*ease((80.-travel+y)*-1./20.))
        reach = 224.*smooth((i-357.)/5.)+8.
        hidden = ease((y-top+reach)/reach)
        # Don't leave tiny strips of an isolated message as its trailing
        # edge grazes the top of the composer.
        for start, end, duration in ((-2.,305.,211.), (305.,884.,176.),
                                      (884.,1180.,194.), (1180.,1650.,168.)):
            retiring = smooth((travel+start-top+duration)/duration)
            scope = ease((row-start+5.)/9.)*ease((end-row+5.)/9.)
            hidden += (1.-hidden)*scope*retiring
        # Release the outgoing bubble as a unit just before it leaves.
        section = f[1060:top]
        section[:] = mix(e.paper[1060:top], section, hidden*moving)
    composer10(e,i,f)
    if i == 0:
        e.clean_lip = f[1543:1580].copy()
    if not 358 <= i <= 385:
        return
    # The moving list is visible through the old 8 pt field. When the
    # field is inset to 28 pt, retain the original glass highlight instead
    # of a sliver of the old coloured row at the top of the lens.
    width = 1045 if i < 358 else (base.RIGHT[i-358] if i < 375 else 1182)
    edge = width-60
    y,x = np.ogrid[-2:35,:W]
    xx = np.minimum(W-1,x + np.round((1122.-edge)*ease((x-478.)/257.)).astype('i'))
    portion = f[top-2:top+35]
    original = e.clean_lip[y+2,xx]
    side = np.minimum(x-220.,edge-x)
    w = ease((22.-y)/21.)
    w = np.maximum(w, ease((33.-side)/16.)*ease((34.-y)/13.))
    w = w*ease((side+13.)/8.)*smooth((i-357.)/3.)*smooth((386.-i)/4.)
    portion[:] = mix(original,portion,w)
    if i == 360 or 366 <= i <= 376:
        # Keep the native text reveal, feathering arriving ink against the
        # bottom highlight while the field grows from one to three lines.
        section = f[1688:1782,252:861]
        ink = ease((216.-np.min(section,axis=2))/54.)
        yy = np.arange(1688.,1782.)[:,None]
        hidden = 1. if i == 360 else ease((yy-1748.)/28.)*smooth((377.-i)/3.)
        clear = np.broadcast_to(np.uint8([201,237,253]),section.shape)
        section[:] = mix(clear,section,ink*hidden)



def main():
    base.control_plate = blank_controls
    base.channel = channel
    base.composer = composer
    base.upload = upload
    base.main()


if __name__ == '__main__':
    main()
