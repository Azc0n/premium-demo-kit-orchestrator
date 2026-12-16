"""Keep the native upload UI, photo and heart in front of the real wallpaper."""
from functools import lru_cache

import cv2 as cv
import numpy as np

import r8walls as native
from layers import asset, diffuse, over, smooth, u8, wallpaper


@lru_cache(1)
def photo():
    # Registration of gallery/05-eiffel.jpg against the unobstructed
    # background of exposure 681 (293 matched features). Same photo,
    # no preview text, icons, particles, or chat bubbles in the kernel.
    original = asset('wallpapers', 'gallery/05-eiffel.jpg')
    transform = np.float32([[2.19169, 0, -161.69], [0, 2.19169, .19]])
    return cv.warpAffine(original, transform, (780, 1170), flags=cv.INTER_LINEAR,
                         borderMode=cv.BORDER_REPLICATE).astype('f')


def amount(i):
    # Follow the actual wallpaper dissolve (measured in uncovered sky).
    if i <= 651:
        return 0.
    if i < 667:
        return (9, 14, 18, 24, 30, 34, 40, 48, 51, 57, 63, 69, 74, 79, 84)[i-652]/84.
    if i <= 851:
        return 1.
    return (82, 78, 75, 69, 63, 57, 52, 48, 43, 37, 33, 25, 23, 16, 14, 9, 2, 0)[i-852]/84.


@lru_cache(1)
def material():
    base = wallpaper('wallpapers', 'Default', 238)
    paper = diffuse(base, 29.)
    paper = paper + .60*(paper-paper.mean(2, keepdims=True))
    city = diffuse(photo(), 32.)
    city = city + .36*(city-city.mean(2, keepdims=True))
    # Avoid crushing the flowers to black or washing white text out in
    # the sky. This is a single optical treatment in screen coordinates.
    sky = smooth((city.mean(2)-107.)/97.)[..., None]
    return np.maximum(0., paper*.75), np.maximum(0., city*(.87-.227*sky))


@lru_cache(1)
def header_mattes(edit):
    # The emulator leaves a cached strip of the previous wallpaper behind
    # the floating controls. Hold the original status glyphs at device x,y.
    y, x = np.ogrid[:200, :780]
    x = x.astype('f')+.5
    y = y.astype('f')+.5
    dx = np.minimum(np.minimum(abs(x-56.4), abs(x-723.6)), np.maximum(abs(x-390.)-232.5, 0.))
    distance = np.hypot(y-155.35, dx)-44.85
    gaps = smooth((distance-.02)/1.05)
    light = 1.-.045*np.exp(-np.maximum(distance, 0.)/5.)
    ink = edit.still(319)[:78].astype('f')
    opacity = np.clip(ink / 255., 0., 1.)
    fields = []
    for source in (wallpaper('wallpapers', 'Default', 238), photo()):
        frosted = diffuse(source[:263], 26.)[:200]
        w = smooth((y-71.)/69.)[..., None]
        out = frosted+(source[:200]-frosted)*w
        if len(fields):
            # The status ink is dark on the day palette. Let only the
            # clock and radio strip diffuse towards the light day chrome.
            out = out + (255.-out)*(.62*smooth((144.-y)/71.))[..., None]
        out[:78] *= opacity
        fields.append(out*light[..., None])
    avatar = smooth((np.hypot(x-157.3, y-155.6)-40.5)/3.1)
    return fields[0], fields[1], gaps, diffuse(fields[1], 26.)[110:200], avatar[110:200]


def header(edit, i, frame):
    a, b, mask, paper, portrait = header_mattes(edit)
    opacity = 1.-smooth((i-849.)/20.)
    over(frame[:200], a+(b-a)*amount(i), mask*opacity)
    # On the native cached toolbar a green wash also remains inside the
    # controls. Remove the cast only from their light material, retaining
    # the portrait and all ink. Let the real photo tint that material.
    if 652 <= i <= 850:
        band = frame[110:200]
        keep = smooth((band.min(2).astype('f')-182.)/42.)
        keep *= portrait
        mix = keep * (1.-mask[110:200])*amount(i)*smooth((850.-i)/8.)
        over(band, 255.*.862+paper*.138, mix)


@lru_cache(1)
def card_mattes(edit):
    y, x = np.ogrid[:339, :418]
    x = x.astype('f')+.5
    y = y.astype('f')+.5
    edge = 39.-np.hypot(np.maximum(0., abs(x-209.)-170.), np.maximum(0., abs(y-169.)-130.))
    cutout = np.hypot(x-209., y-106.7)
    border = np.clip(edge+.55, 0., 1.)
    visible = smooth((cutout-74.75)/1.1)
    # Recover antialiased white type from the 60% native material using
    # the registered photograph behind the label. No font recreation.
    source = edit.still(681)[704:1043, 181:599].astype('f')
    old = photo()[704:1043, 181:599]*.60
    ink = np.mean((source-old)/(255.-old), axis=2)
    ink = np.clip((ink-.032)/.963, 0., 1.)*((x>65)&(x<353)&(y>210)&(y<286))
    return border, visible, ink


def label(edit, i, tile):
    if i >= 651:
        return card_mattes(edit)[2]*smooth((i-651.)/6.)
    # While progress is changing, use each recorded percentage and keep
    # the live ellipsis. Resolve the two text runs on opposite sides of
    # the upload completion, never as two superimposed strings.
    raw = tile if i <= 644 else edit.still(644)[704:1043, 181:599]
    ink = np.zeros((339, 418), 'f')
    src = raw[211:284, 62:355].astype('f').min(2)
    baseline = 31. if i <= 614 else 3.
    ink[211:284, 62:355] = np.clip((src-baseline)/(254.-baseline), 0., 1.)
    return ink*(1.-smooth((i-646.)/5.))


def track(edit, i, frame):
    if i <= 618:
        # On pop, Review 9 exposes take frame 612 beneath the preview.
        # Register the top edge of the original dark material itself.
        return int(np.flatnonzero(frame[675:873, 229, 0] < 60.)[0])+675
    if i <= 691:
        return 704
    if i <= 714:
        ref = edit.still(681)[764:833, 349:434, 1]
        match = cv.matchTemplate(frame[:, 349:434, 1], ref, cv.TM_CCOEFF_NORMED)
        assert match.max() > .69
        return int(match.argmax())-60
    if i < 838:
        return 395
    return 395 + (7, 28, 64, 116, 181, 253, 328, 401, 465, 517, 558, 591, 616, 634)[i-838]


def scroll(edit, i, frame, y):
    # The AVD moved 35, 16 and 53 px in three successive exposures.
    # Keep every native sticker pose and move the three foreground
    # elements together over the fixed, registered Eiffel background.
    target = (699, 684, 660, 628, 591, 551, 514, 484, 460, 441, 426,
              414, 405, 399, 396, 395)[i-692]
    shift = target-y
    reference = u8(photo())
    old = frame.copy()
    frame[200:1067] = reference[200:1067]
    native.lift_pose(frame, old, reference, 0, 779, 200, y-3, shift)
    native.lift_pose(frame, old, reference, 0, 270, y+340, 1067, shift)
    # The native thumbnail is already resolved before this scroll.
    # During the handoff the device briefly reloads the same image in
    # low resolution. Hold its full-resolution exposure through the move.
    native_tile = edit.still(681)[704:1043, 181:599]
    h = min(339, 1067-target)
    frame[target:target+h, 181:599] = native_tile[:h]
    return target


def card(edit, i, frame):
    y = track(edit, i, frame)
    if 692 <= i <= 707:
        y = scroll(edit, i, frame, y)
    end = min(y+339, 1067)
    height = end-y
    region = np.s_[y:end, 181:599]
    tile = frame[region]
    edge, aperture, _ = card_mattes(edit)
    bg, city = material()
    mix = amount(i)
    frost = bg[region]+(city[region]-bg[region])*mix
    ink = label(edit, i, tile)[:height, :, None]
    frost += (255.-frost)*ink
    alpha = aperture[:height].copy()
    # Restore only the original exterior around antialiased corners.
    # This also removes a dark fringe left by Android's black placeholder.
    raw = wallpaper('wallpapers', 'Default', 238)[region]
    backing = raw+(photo()[region]-raw)*mix
    base = backing+(frost-backing)*edge[:height, :, None]
    # The old black placeholder reaches one row above the shape.
    # Use the real wallpaper around its rim to avoid a dark fringe.
    alpha[:] *= smooth((edge[:height]+.12)/.14)
    if i < 709 or 838 <= i <= 849:
        for rim in (np.s_[y-2:y, 177:603], np.s_[y:end, 179:181], np.s_[y:end, 599:601]):
            under = wallpaper('wallpapers', 'Default', 238)[rim]
            frame[rim] = u8(under + (photo()[rim]-under)*mix)
    if 709 <= i < 838 and y == 395:
        # Live particles in front of the stationary card stay in the
        # capture. Do not pass their reds and yellows to the blur.
        fixed = edit.still(716)[region]
        residual = np.max(cv.absdiff(tile, fixed), axis=2).astype('f')
        alpha *= 1.-smooth((residual-5.)/17.)
    if i >= 849:
        alpha *= 1.-smooth((y-986.)/63.)
    over(tile, base, alpha)


def grade(edit, i, frame):
    if i < 604:
        return native.fix(edit, i, frame)
    if i < 618:
        if i <= 612:
            frame = edit.still(612).copy()
        header(edit, i, frame)
        card(edit, i, frame)
        # Retain the native page shadow but taper it through the bottom of
        # the status area, where the clock is held in device coordinates.
        hold = frame[80:111].copy()
        result = native.leave(edit, i, frame)
        left = round(780.*native.ease((i-603.)/15.))
        x = np.arange(780, dtype='f')
        fade = smooth((left-x)/24.)*smooth((111.-np.arange(80, 111, dtype='f'))/31.)[:, None]
        over(result[80:111], hold, fade)
        return result
    if i >= 849:
        native.tint_header(edit, frame)
    header(edit, i, frame)
    if 838 <= i < 852:
        frame = native.close_chat(edit, i, frame)
    if i < 852:
        card(edit, i, frame)
    if 693 <= i <= 843:
        # Feather only where the upper sticker crosses behind the header.
        # The app clips live animation abruptly at y=200. Recover the soft
        # transition in the first 7 dp without diffusing the title itself.
        strength = smooth((i-693.)/3.)*smooth((843.-i)/5.)
        foreground = frame[200:224]
        y = np.arange(24, dtype='f')[:, None]
        over(foreground, photo()[200:224], smooth((13.-y)/14.)*strength*.92)
    if 852 <= i < 869:
        frame = native.edge_out(edit, i, frame)
    if i > 846:
        native.composite(frame[1081:], edit.still(0)[1081:], native.ease((i-846.)/13.))
        if i >= 861:
            start = edit.still(0).copy()
            native.tint_header(edit, start)
            native.composite(frame, start, native.ease((i-861.)/8.))
    return frame
