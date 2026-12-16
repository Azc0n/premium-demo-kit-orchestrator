"""Expose the upper part of the AVD channel take without changing the UI scale."""
import json
import subprocess
import tempfile
from functools import lru_cache

import cv2 as cv
import numpy as np

import r8ad
import r8glide
from layers import over, smooth, wallpaper

SHIFT = 160
ORIGIN = 526 - SHIFT


@lru_cache(1)
def take(edit):
    # The original WebM contains the complete 1206x2622 viewport. Decode
    # the final 280 selected samples, this time from 160 px higher up.
    exposure = json.loads(next(edit.out.glob('*.picks.json')).read_text())['picks'][:edit.n]
    values = sorted(set(exposure))

    def selector(ns):
        if len(ns) < 48:
            return '+'.join('eq(n,%d)' % n for n in ns)
        mid = len(ns)//2
        return 'if(lt(n,%d),%s,%s)' % (ns[mid], selector(ns[:mid]), selector(ns[mid:]))

    vf = ("select='%s',crop=1206:1809:0:%d:exact=1,"
          "scale=780:1170:in_color_matrix=bt601:in_range=tv:"
          "flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,"
          "format=rgb24,settb=1/60,setpts=N") % (selector(values), round(ORIGIN*1206/780))
    with tempfile.TemporaryFile() as temp:
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '3', '-filter_threads', '1',
                        '-i', next(edit.out.glob('*.raw.webm')), '-an', '-vf', vf,
                        '-fps_mode', 'passthrough', '-frames:v', str(len(values)),
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=temp, check=True)
        data = np.memmap(temp, dtype=np.uint8, mode='r', shape=(len(values), 1170, 780, 3))
        return [data[j] for j in np.searchsorted(values, exposure)]


def scroll(raw, i, frame, bg):
    track = r8glide.plan('no_ads').get(i)
    if track:
        shift, other, travel, _ = track
        # Let the foreground glide while holding the real paper still.
        def move(j, begin, end, distance):
            source = raw[j][begin+distance:end+distance]
            paper = bg[begin+distance:end+distance]
            alpha = np.max(abs(source-paper), axis=2)
            alpha = cv.dilate(alpha, np.ones((3, 3), 'u1'))
            frame[begin:end] = bg[begin:end]
            over(frame[begin:end], source, smooth((alpha-8.)/17.))

        if shift > 0:
            move(i, 0, 1020, shift)
        else:
            move(other, 0, -shift, shift-travel)
            move(i, -shift, 1020, shift)
    frame[:1020, 772:] = bg[:1020, 772:]


def film(raw, i, frame):
    # Same native 24 Hz exposure clock as Review 9, with the entire movie
    # now visible. The frame-212 film cut must stay instantaneous.
    start, end = SHIFT-125, SHIFT+245
    roi = np.s_[start:end, 25:662]
    if 102 < i <= 124:
        # The higher crop also exposes the bottom of the movie before
        # the tap. Align the last exposure as the channel starts moving.
        source = (102, 105, 107, 110, 112, 115, 117, 120, 122, 125)
        phase = (i-102.)/2.5
        k = int(phase)
        roi = np.s_[:113, 25:662]
        a = raw[source[k]][roi]
        b = raw[source[k+1]][roi] if k < 8 else raw[125][16:129, 25:662]
        frame[roi] = interpolate(a, b, phase-k)
        return
    if i == 239:
        from r8cadence import middle
        frame[roi] = middle(raw[238][roi], raw[240][start-24:end-24, 25:662])
        return
    if not 139 < i < 238 or i in (211, 212, 213):
        return
    slot = (i-139)/2.5 if i < 211 else 31+(i-213)/2.5
    k = int(slot)
    fraction = slot-k
    a, b = [raw[j][roi] for j in r8ad.exposures[k:k+2]]
    frame[roi] = interpolate(a, b, fraction)


def interpolate(a, b, fraction):
    if fraction < 1e-5:
        return a
    ga, gb = [cv.cvtColor(buf, cv.COLOR_RGB2GRAY) for buf in (a, b)]
    dis = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    y, x = np.indices(ga.shape, dtype='f')
    grid = np.dstack([x, y])

    def advect(img, field, amount):
        q = grid-field*amount
        local = cv.remap(field, q, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE)
        return cv.remap(img, grid-(field*.37+local*.63)*amount, None, cv.INTER_CUBIC,
                        borderMode=cv.BORDER_REFLECT)
    left = advect(a, dis.calc(ga, gb, None), fraction)
    right = advect(b, dis.calc(gb, ga, None), 1.-fraction)
    return cv.addWeighted(left, 1.-fraction, right, fraction, 0.)


def channel(edit, i):
    from bars import toolbar
    from r9bottom import show_handle
    raw = take(edit)
    frame = raw[i].copy()
    paper = wallpaper('no_ads', 'Gaming', ORIGIN)
    scroll(raw, i, frame, paper)
    film(raw, i, frame)
    # Keep the final content fully in the clear up to the bar. The next
    # poll starts at y=1010 in this crop. Hold it below the stationary
    # controls until the feed actually begins moving again.
    if 92 <= i <= 239:
        frame[1008:1020] = paper[1008:1020]
    mask = smooth((np.arange(968, 1170, dtype='f')-995.)/25.)
    over(frame[968:], toolbar(edit), mask[:, None])
    show_handle(edit, frame)
    return frame
