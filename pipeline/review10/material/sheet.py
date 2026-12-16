"""Continue the profile through the open lower edge of the iOS viewport."""
from functools import lru_cache

import cv2 as cv
import numpy as np


def ease(t):
    u = np.clip(t, 0., 1.)
    return u*u*(3.-2.*u)


@lru_cache(1)
def reference(still):
    # The disclosed rows sit at their true size behind the clipped host.
    # Register their baseline against a clean exposure of this same group.
    f = still(85)
    plate = f.copy()
    paper = np.median(f[1740:1792, 473:710], axis=(0, 1)).astype('u1')
    plate[1720:] = paper
    x = np.minimum(np.arange(1206), np.arange(1206)[::-1])
    edge = (x < 49)[None, :] & (np.arange(1809)[:, None] >= 1570)
    plate[edge] = paper
    plate[(x < 111)[None, :] & (np.arange(1809)[:, None] >= 1660)
          & (np.min(f, axis=2) < 220)] = paper
    return plate


def lower_group(still, f, y0, bottom, left, right, delta, hide=None):
    # The capture's visible usefulHeight creates an artificial rounded
    # lower edge inside the physical screen. Keep the real inset list
    # corners. Move the clean client rows rigidly with the profile.
    y, x = np.ogrid[y0:bottom, :1206]
    mask = ease((y-y0)/14.) * ease((x-left+1.5)/2.) * ease((right-x+.5)/2.)
    if hide is not None:
        mask *= hide(x, y)
    plate = reference(still)
    src = plate[np.minimum(np.arange(y0, bottom)-delta, 1808)]
    if delta == -77 and hide is not None:
        # At dismissal this same group is already translucent. Sample
        # its background from the clear strip at the right of its label.
        row = np.median(f[y0:bottom, 386:426], axis=1).astype('f')
        # Suppress ink only in the estimate of the material.
        row = cv.morphologyEx(row, cv.MORPH_CLOSE, np.ones((71, 1), 'u1'))
        row = cv.GaussianBlur(row, (1, 31), 8.)
        ground = np.median(src[:, 386:426], axis=1).astype('f')
        ground = cv.morphologyEx(ground, cv.MORPH_CLOSE, np.ones((71, 1), 'u1'))
        src = np.clip(np.rint(row[:, None, :] +
                      .38 * (src.astype('f') - ground[:, None, :])), 0, 255).astype('u1')
        inside = np.minimum(x-left, right-x)
        mask *= np.maximum(ease((74.-inside)/30.) * ease((y-y0)/110.),
                           ease((y-bottom+182.-inside*.75)/87.))
    layer = f[y0:bottom]
    alpha = mask.astype('f')
    cv.blendLinear(src, layer, alpha, 1.-alpha, layer)


def floating(still, f, i, box):
    # The title capsule starts with its native radius. Expand the exposed
    # lower ends along the moving sides before they meet the viewport.
    left, right, floor, r = box
    for reverse in (False, True):
        panel = f[:, ::-1] if reverse else f
        offset = 1206-right if reverse else left
        height = 214
        width = 227
        view = panel[floor-height:floor, offset:offset+width]
        y, x = np.ogrid[:height, :width]
        radius = np.hypot(np.maximum(r-x-.5, 0.), np.maximum(r+y+.5-height, 0.))
        rect = ease((r-radius+1.)/1.5) if r else 1.
        # A horizontal run of actual profile material at this exposure.
        # No control, text or wallpaper is used as a background sample.
        original = f[floor-height:floor, 674:788]
        if i >= 159:
            original = f[floor-height:floor, 389:425]
            if reverse:
                # The frosted menu extends to the profile edge. Continue
                # its captured tint, with no edge of the chat underneath.
                original = f[floor-height:floor, 875:945]
        field = np.median(original, axis=1).astype('u1')[:, None, :]
        sample = np.broadcast_to(field, view.shape).copy()
        weight = ease((np.hypot(np.maximum(201.-x, 0.), np.maximum(201.-height+y, 0.))-164.)/18.) * rect
        weight *= ease((224.-x)/20.) * ease(y/12.)
        if 64 <= i <= 67:
            # Recover the ink on the parent rows exposed by opening the
            # corners. The actual off-centre baseline is still visible.
            delta = {64: -232, 65: -187, 66: -135, 67: -114}[i]
            plate = reference(still)
            base = plate[:, ::-1] if reverse else plate
            ref = base[floor-height-delta:floor-delta, offset:offset+width].astype('f')
            ink = ref - np.median(plate[floor-height-delta:floor-delta, 674:788], axis=1)[:, None, :]
            alpha = {64: .09, 65: .32, 66: .68, 67: .86}[i]
            sample = np.clip(np.rint(field + ink*alpha), 0, 255).astype('u1')
        if i == 159 and reverse:
            # The shrinking menu is a separate, translucent child. Its
            # right edge crosses the profile before its lower edge does.
            outside = f[floor-height:floor, 389:425]
            base = np.median(outside, axis=1).astype('u1')[:, None, :]
            gate = ease((x+offset-79.)/9.)[..., None]
            sample = np.rint(sample * gate + base * (1.-gate)).astype('u1')
        weight = weight.astype('f')
        view[:] = cv.blendLinear(sample, np.ascontiguousarray(view), weight, 1.-weight)


def profile_floor(still, i, f):
    if i in (62, 63, 64):
        box = {62: (147, 1058, 858, 145), 63: (109, 1105, 1034, 100), 64: (97, 1117, 1091, 61)}[i]
        floating(still, f, i, box)
    if i in (65, 66, 67):
        box = {65: (65, 1142, 1233, 37), 66: (37, 1166, 1399, 14), 67: (30, 1174, 1463, 0)}[i]
        floating(still, f, i, box)
    if 68 <= i <= 105:
        edges = [(18, 1188, 1584), (10, 1197, 1662), (6, 1202, 1727),
                 (4, 1204, 1752), (2, 1206, 1794)]
        left, right, floor = edges[i-68] if i < 73 else (0, 1206, 1809)
        offsets = (-77, -51, -32, -24, -11, 7, 13, 17, 18, 18, 16, 14, 12,
                   9, 7, 4, 2, 0, -2, -3, -4, -5, -6, -6)
        dy = offsets[i-68] if i <= 91 else (-7 if i < 103 else -6)
        def protect(x, y):
            # Avoid the real popover and its shadow as they descend.
            return np.maximum(ease((y-1601.)/38.), np.maximum(ease((355.-x)/90.), ease((x-1121.)/25.)))
        lower_group(still, f, 1375+dy, floor, left, right, dy, protect if i >= 103 else None)
    if i == 155:
        # The menu is already open. Its own corners and shadow remain live.
        base = still(154)
        y, x = np.ogrid[1530:1809, :1206]
        weight = (ease((y-1530.)/66.) * np.maximum(ease((219.-x)/110.), ease((x-1132.)/10.)))
        weight = np.maximum(weight, ease((y-1778.)/9.))
        weight = np.maximum(weight, ease((y-1731.)/33.) * ease((x-1085.)/21.))
        region = f[1530:]
        weight = weight.astype('f')
        cv.blendLinear(base[1530:], region, weight, 1.-weight, region)
    if 156 <= i <= 158:
        left, right, floor, dy = [(4, 1202, 1743, -27), (10, 1196, 1662, -52),
                                   (16, 1191, 1584, -77)][i-156]
        def clear(x, y):
            x0, x1, base = [(469, 1132, 1752), (483, 1130, 1725), (501, 1128, 1683)][i-156]
            dx = np.maximum(np.maximum(x0 + 88.-x, x-x1+88.), 0.)
            dy = np.maximum(y-base+88., 0.)
            return ease((np.hypot(dx, dy)-87.)/4.)
        lower_group(still, f, 1340+dy, floor, left, right, dy, clear)
        if i == 158:
            # Restore the composer exposed as the old alert recedes.
            # The original shadow otherwise retains a red label.
            # Retain the menu's own blank lower lip before the
            # composer crosses it. Subpixel red strokes cannot survive
            # this edge when it is subsampled to 4:2:0.
            f[1670:1683, 620:958] = f[1653:1666, 620:958]
            plate = still(58)
            y, x = np.ogrid[1682:1746, 487:1153]
            weight = ease((y-1682.)/1.2) * ease((1746.-y)/25.)
            weight = weight * ease((x-487.)/56.) * ease((1153.-x)/76.)
            region = np.s_[1682:1746, 487:1153]
            cv.blendLinear(plate[region], f[region], weight.astype('f'),
                           (1.-weight).astype('f'), f[region])
    if 159 <= i <= 162:
        box = [(43, 1163, 1367, 0), (82, 1123, 1146, 35),
               (109, 1099, 1032, 79), (138, 1068, 915, 135)][i-159]
        floating(still, f, i, box)
    return f


def missed_refresh(edit, midway):
    # The opening and closing tracks pass through the same pose: y of
    # the anonymous-number row at 3× is within one pixel. Use that real
    # exposure before compositing the live closing menu, keeping the
    # latest chat and composer visible below it.
    f = edit.still(69).copy()
    # Keep the genuine avatar/action pose of the upper part of the
    # presentation where no text or row crosses the moving boundary.
    f[:486] = midway[:486]
    alpha = ease((np.arange(486, 540)-486.)/54.).astype('f')[:, None]
    weight = np.broadcast_to(alpha, (54, 1206)).copy()
    cv.blendLinear(f[486:540], midway[486:540], weight, 1.-weight, f[486:540])
    f[1662:] = edit.still(158)[1662:]
    # Use the closing take's faint actions. Keep labels on their native
    # glyph baselines rather than the deformed in-between exposure.
    under = edit.still(156)
    panel = f[736:1073, :469]
    old = under[756:1093, :469]
    y, x = np.ogrid[736:1073, :469]
    mask = ease((y-736.)/28.) * ease((1073.-y)/37.) * ease((x-18.)/36.) * ease((469.-x)/15.)
    cv.blendLinear(old, panel, mask.astype('f'), (1.-mask).astype('f'), panel)
    return f
