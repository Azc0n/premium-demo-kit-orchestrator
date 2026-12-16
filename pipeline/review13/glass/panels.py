"""Reframe the recorded Android settings and restore the empty form on entry."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import cv2 as cv
from layers import u8, over, smooth

ROOT = Path(__file__).resolve().parents[3]
DISTANCE = 176
sys.path.insert(0,str(ROOT / "pipeline/review5-android"))


@lru_cache(1)
def party():
    # The same surprise party as the iOS demo. Use the original high-resolution
    # group portrait from the simulator before the sheet dims it.
    src = ROOT / '.local/review9/ios17/takes/n24/todo/source/take.mp4'
    movie = cv.VideoCapture(str(src), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 2])
    ok, still = movie.read()
    movie.release()
    assert ok and still.shape[1] == 1206
    icon = cv.cvtColor(still[202:316, 1035:1149], cv.COLOR_BGR2RGB)
    return cv.resize(icon, (81, 81), interpolation=cv.INTER_AREA)


def install_checklist():
    import r8todo
    old_status, old_fix = r8todo.status, r8todo.fix

    def chat(edit, frame, form=False):
        if form:
            return old_status(edit, frame, True)
        # The status bar in the source already has the chat's gradient and
        # the native soft depth falloff. Restore its own dark system symbols
        # (from when the picker opens), preserving the actual wallpaper.
        reference = edit.still(76)
        sample = np.s_[123:145, :7]
        gain = frame[sample].mean() / reference[sample].mean()
        for x, r in ((43, 139), (648, 749)):
            area = np.s_[22:77, x:r]
            over(frame[area], reference[area].astype('f')*gain,
                 np.clip(3. * r8todo.glyphs(edit)[area], 0., 1.))
        y, x = np.ogrid[115:196, 116:197]
        alpha = np.clip(41. - np.hypot(x-156., y-155.), 0., 1.)
        over(frame[115:196, 116:197], party() * (.80*gain), alpha)
        return frame

    def checklist(edit, i, f):
        edit.prefetch([76,120,130,239,268,295])
        if 81 <= i < 131:
            # In the take, the placeholder is still opaque on frame 120.
            # Present that live state throughout the push and fade it only
            # as the native typing animation begins.
            class View:
                def still(self, n):
                    return edit.still(120 if n == 130 else n)
            if i <= 105:
                if not hasattr(edit, 'empty'):
                    edit.empty = View()
                return r8todo.push(edit.empty, i)
            out = chat(edit, edit.still(120).copy(), True)
            if i >= 123:
                field = np.s_[391:472, 43:200]
                blank = edit.still(125)[field]
                over(out[field], blank, smooth((i-122.) / 6.))
                over(out[field], f[field], smooth((i-126.) / 4.))
            return out
        return old_fix(edit, i, f)

    r8todo.status, r8todo.fix = chat, checklist


@lru_cache(1)
def lower_screen(edit):
    # The 2:3 crop stops at the switch. Recover its own explanatory text
    # from the full 402x874dp Android frame, before the compact edit.
    picks = next(edit.out.glob('*.enA.picks.json'))
    webm = picks.with_name(picks.name.replace('picks.json', 'raw.webm'))
    n = json.loads(picks.read_text())['picks'][335]
    vf = (f"select='eq(n,{n})',scale=780:1696:in_color_matrix=bt601:in_range=tv:"
          "flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24")
    pixels = subprocess.check_output(['ffmpeg', '-v', 'error', '-threads', '3',
        '-filter_threads', '1', '-i', webm, '-vf', vf, '-frames:v', '1', '-f', 'rawvideo', '-'])
    return np.frombuffer(pixels, np.uint8).reshape(1696,780,3)[1170:]


def offset(edit, frame, dy):
    page = np.concatenate((frame, lower_screen(edit)))
    if dy == DISTANCE:
        moved = page[DISTANCE:DISTANCE+1170].copy()
    else:
        moved = cv.warpAffine(page, np.float32([[1,0,0],[0,1,-dy]]),
                              (780,1170), flags=cv.INTER_CUBIC)
    # Keep all three native controls and let the topmost row scroll
    # under their material. The list starts at y=217 in the static take.
    y = np.arange(217, dtype='f')[:,None]
    over(moved[:217], frame[:217], smooth((217.-y) / 35.))
    return moved


def scroll(edit, i, frame):
    if 307 < i <= 448:
        t = np.clip((i-307.) / 43., 0., 1.)
        u = smooth(t)
        return offset(edit, frame, DISTANCE * (1. - (1.-u)**1.6))
    if 449 <= i <= 470:
        from finish import swap_frame
        # Recalculate just the receding settings card. Retain the live
        # foreground profile, shadows, and the status-bar handoff.
        start = edit.still(448)
        moved = offset(edit, start, DISTANCE)
        zero = np.zeros_like(start)
        def back(layer):
            return swap_frame(layer, zero, (i-448.)/34., 1.).astype('f')
        return u8(frame + (back(moved) - back(start)))
    return frame
