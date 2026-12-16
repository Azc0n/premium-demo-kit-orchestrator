"""Diffuse the wallpaper inside native Android service bubbles only.

Operate in RGB, before the highlight, the menu shutter and the final encode.
Colored inline stickers and text stay on the live foreground of every frame.
"""
from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np


@lru_cache(2)
def materials(compact):
    # The same Valentine artwork is behind both chats. The checklist starts
    # 123 dp down the 402 dp native viewport, the sharing clip at the top.
    root = Path(__file__).resolve().parents[1]
    path = root/'review5-android/clips/pm_noforwards/assets/review-bg/Valentine.png'
    original = cv.imread(str(path))
    if original is None or original.shape != (2556, 1179, 3):
        raise ValueError(f'Missing service wallpaper: {path}')
    paper = cv.resize(original, (782, 1696), interpolation=cv.INTER_AREA)
    x, y = (0, 238) if compact else (1, 0)
    paper = paper[y:y+1170, x:x+780, ::-1].astype('f')
    if compact:
        # Measured registration of the compact emulator crop.
        paper = cv.warpAffine(paper, np.float32([[1, 0, -.75], [0, 1, -1.25]]),
                              (780, 1170), borderMode=cv.BORDER_REPLICATE)
    small = cv.resize(paper, (130, 195), interpolation=cv.INTER_AREA)
    soft = cv.resize(cv.GaussianBlur(small, (0, 0), 4.2), (780, 1170), interpolation=cv.INTER_CUBIC)
    rose = [186., 112., 150.] if compact else [175., 113., 155.]
    surface = np.float32(rose)+(soft-np.float32([210., 164., 197.]))*np.float32([.86, .76, .85])
    return paper*.60, surface


def shapes(frame, top, bottom):
    # Preserve the real silhouette of wrapped labels. They can have a long
    # first row and a narrower, centered second row with curved shoulders.
    dark = cv.inRange(frame[top:bottom], (53, 42, 51), (164, 133, 154))
    closed = cv.morphologyEx(dark, cv.MORPH_CLOSE, np.ones((5, 9), 'u1'))
    outlines, _ = cv.findContours(closed, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    for contour in outlines:
        x, y, w, h = cv.boundingRect(contour)
        if w < 149 or h > 121 or h < 3 or abs(x+w/2-390) > 19:
            continue
        left, right = max(0, x-2), min(780, x+w+2)
        first, last = max(top, top+y-2), min(bottom, top+y+h+2)
        mask = np.zeros((last-first, right-left), 'u1')
        cv.drawContours(mask, [contour], -1, 1, -1, offset=(-left, top-first))
        yield np.s_[first:last, left:right], mask


def diffuse(frame, region, mask, compact, gain=1.):
    dst = frame[region]
    bg, target = [a[region] for a in materials(compact)]
    pix = dst.astype('f')/gain
    # Decompose the photographed type on the original 60% wallpaper. Move
    # only the transmitted background toward the diffused material.
    base = 255.-bg
    diff = pix-bg
    alpha = np.clip((base*diff).sum(2)/(base*base).sum(2), 0., 1.)
    glyphs = cv.dilate(np.float32(alpha > .19), np.ones((3, 3), 'u1'))
    ink = np.clip((alpha-.025)/.975, 0., 1.)*glyphs
    # Residual color belongs to emoji, not to wallpaper or white glyphs.
    error = np.max(np.abs(diff-base*alpha[..., None]), axis=2)
    weight = np.clip((28.-error)/17., 0., 1.)
    kernel = np.ones((3, 3), 'u1')
    edge = cv.dilate(mask, kernel)-cv.erode(mask, kernel)
    rim = np.clip(1.-diff.mean(2)/(.66667*bg.mean(2)), 0., 1.)
    weight = np.where(edge != 0, rim, mask*weight)
    out = target+(255.-target)*ink[..., None]
    # Preserve native antialiasing at the actual capsule boundary.
    delta = np.where(edge[..., None] != 0, target-bg, out-pix)
    dst[:] = np.uint8(np.clip(.5+dst+delta*(weight*gain)[..., None], 0., 255.))


def checklist(frame, i):
    if 329 <= i < 540:
        for region, mask in shapes(frame, 498, 1067):
            diffuse(frame, region, mask, True)
    elif 540 <= i < 567:
        # Once breakup starts, each particle exposes either untouched
        # wallpaper, printed ink, or the corresponding native service tint.
        region = np.s_[498:1067, 8:772]
        bg, target = [a[region] for a in materials(True)]
        dst = frame[region]
        error = np.max(np.abs(dst-bg), axis=2)
        weight = np.clip((35.-error)/16., 0., 1.)*np.clip((567.-i)/22., 0., 1.)
        dst[:] = np.uint8(np.clip(.5+dst+(target-bg)*weight[..., None], 0., 255.))
    return frame


def finish_particles(edit, frame, i):
    # The Belarusian take starts disintegrating eight ticks later. Decay
    # its residual particles onto the same chat without holding the last
    # frame or fading a second copy of the animated sticker over the first.
    if edit.code != 'be':
        return frame
    if i == 0:
        edit.clean_chat = frame.copy()
    if i <= 568:
        return frame
    amount = (i-568.)/31.
    fade = .88*amount*amount*(3.-2.*amount)
    out = cv.addWeighted(frame, 1.-fade, edit.clean_chat, fade, 0.)
    roi = np.s_[543:975, 105:535]
    # Median estimates reject isolated particles while retaining coherent
    # movement of the party horn. Keep its current exposure up to the seam.
    current = cv.medianBlur(frame[roi], 7)
    rest = cv.medianBlur(edit.clean_chat[roi], 7)
    delta = cv.absdiff(current, rest).max(2)
    moving = cv.GaussianBlur(np.float32(delta > 50), (11, 11), 2.)
    live = np.clip((moving-.14)*2., 0., 1.)[..., None]
    out[roi] = np.uint8(.5+out[roi]+(frame[roi].astype('f')-out[roi])*live)
    return out


class Sharing:
    def __init__(self, settled):
        self.rows = list(shapes(settled, 929, 1064))
        if len(self.rows) != 1:
            raise ValueError(f'Expected one sharing notice, found {len(self.rows)}')

    def apply(self, frame):
        region, mask = self.rows[0]
        # The native menu dims the entire screen, including the service
        # text. Estimate that gain on the local white ink on this exposure.
        white = frame[region].max(2)
        gain = np.clip(np.percentile(white, 98.5)/254., .75, 1.)
        diffuse(frame, region, mask, False, float(gain))
