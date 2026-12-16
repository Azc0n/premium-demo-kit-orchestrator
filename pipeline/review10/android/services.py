"""Extract the native white foreground and diffuse only the service material."""
from functools import lru_cache

import cv2 as cv
import numpy as np

from layers import diffuse, smooth, u8, wallpaper


@lru_cache(2)
def surfaces(offset):
    # The AVD recorded the doodles at 60% brightness inside the chips.
    # Recover the unfrosted value *per pixel*. The second surface follows
    # the softer, more saturated treatment of these same messages on iOS.
    paper = wallpaper('pm_noforwards', 'Valentine', offset)
    soft = diffuse(paper, 22.)
    # Matched on the empty bands above the captured white text. The
    # checklist is warmer than the Disable Sharing chip.
    rose = np.array([188., 115., 151.] if offset else [184., 120., 164.], 'f')
    surface = rose + (soft-np.array([210., 164., 197.], 'f'))*np.array([.86, .76, .85], 'f')
    if offset:
        # Subpixel registration of the AVD surface in the compact take,
        # measured separately on the empty strips between the text runs.
        paper = cv.warpAffine(paper, np.float32([[1, 0, -.75], [0, 1, -1.25]]),
                              (780, 1170), borderMode=cv.BORDER_REPLICATE)
    return paper * .60, surface


def chip(frame, y, width, offset=238, gain=1., lift=0., strength=1., particles=False):
    # The measured width/height bound the affected region. Estimate actual
    # subpixel coverage from the current take, including dimmers, the moving
    # composer edge and the original antialiasing of the type and checkmark.
    x = (780-width)//2
    region = np.s_[y-1:min(1066, y+45), x:780-x]
    dst = frame[region]
    if not len(dst):
        return
    bg, tint = [a[region] for a in surfaces(offset)]
    pix = (dst.astype('f')-lift)/gain
    dy, dx = np.ogrid[y-1:y-1+len(dst), x:780-x]
    dist = np.hypot(dy.astype('f')-y-20.95, np.maximum(0., abs(dx.astype('f')-389.5)-width*.5+21.8))
    edge = smooth((dist-19.)/1.4)
    # Projection on the line from old material to white gives the true
    # foreground alpha. Leave coloured animated TGS poses in the take.
    base = 255.-bg
    delta = pix-bg
    alpha = np.clip((delta*base).sum(2)/(base*base).sum(2), 0., 1.)
    alpha = np.clip((alpha-.023)/.977, 0., 1.)
    # Reject the last low-contrast traces of the wallpaper pattern unless
    # the pixel is at the edge of an actual printed glyph.
    letters = cv.dilate(np.float32(alpha > .20), np.ones((3, 3), 'u1'))
    alpha *= letters
    residual = delta-base*alpha[..., None]
    chroma = np.max(np.abs(residual), axis=2)
    emoji = (dx > 346) & (dx < 448) & (dy >= y+2) & (dy < y+41) & (width > 426)
    coverage = np.where(emoji, 1.-smooth((chroma-11.)/18.), 1.)
    # Only the rim can contain a mix of paper and the .60 service tint.
    rim = np.clip(1.-np.maximum(0., delta.mean(2))/(bg.mean(2)*2./3.), 0., 1.)
    coverage = coverage*(1.-edge) + rim*edge
    if particles:
        coverage *= 1.-smooth((np.max(abs(delta), axis=2)-19.)/26.)
    weight = coverage * np.clip(22.7-dist, 0., 1.) * strength
    coloured = tint + (255.-tint)*alpha[..., None]
    dst[:] = u8(dst + (coloured-pix)*(weight*gain)[..., None])


def service(edit, i, frame):
    if edit.key == 'pm_noforwards':
        if 305 <= i <= 629:
            # Read the native dimmer strength and respect the original white
            # shutter. Do not change the image of the phone after the flash.
            lift = {627: .077, 628: .30, 629: .68}.get(i, 0.)*255.
            whites = frame[1008:1040, 190:590].max(axis=2)
            gain = max(.29, (np.percentile(whites, 97)-lift)/255.)
            chip(frame, 1003, 426, 0, gain, lift)
        return frame

    if i <= 38 or i >= 562:
        # The same material is used for the compact Today divider.
        gain = float(frame[410:426, 215:336].mean()/254.) if 30 <= i <= 37 else 1.
        if i == 38:
            gain = .8
        strength = 1. if i <= 38 else smooth((i-562.)/22.)
        chip(frame, 351, 104, gain=gain, strength=strength, particles=562 <= i <= 586)
    if 330 <= i < 540:
        # Track row 1 on the native scroll, including the first few pixels
        # revealed above the input. Rows are spaced by 59 px on this AVD.
        zone = cv.cvtColor(frame[751:1067, 120:660], cv.COLOR_RGB2GRAY)
        rows = np.flatnonzero((zone < 129).sum(1) > 157)
        if len(rows):
            first = 751+int(rows[0])
            for j, width in enumerate((484, 570, 528, 500, 482)):
                y = first + j*59
                if y < 1066:
                    chip(frame, y, width)
    elif 540 <= i <= 567:
        # The Android particle breakup is real. Track only the scattering
        # bits of service material and keep every foreground particle live.
        region = frame[730:1066, 74:706]
        bg, tint = [a[730:1066, 74:706] for a in surfaces(238)]
        delta = region.astype('f')-bg
        coverage = 1.-smooth((np.max(abs(delta), axis=2)-14.)/16.)
        gain = 1.-smooth((i-545.)/22.)
        region[:] = u8(region + (tint-bg)*(gain*coverage)[..., None])
    return frame
