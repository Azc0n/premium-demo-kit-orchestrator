"""Reject a take whose scripted scroll lost or repeated a position.

A scroll on the clip grid has one position per frame, so its speed is a
smooth curve. When the emulator misses a presentation the list rests for one
frame and then catches up. The measurement follows the list alone: stickers,
movies and the wallpaper keep their own time.
"""
import cv2 as cv
import numpy as np

TOP, BOTTOM, REACH = 262, 1032, 126


def profile(frame):
    area = cv.cvtColor(frame[TOP:BOTTOM, 36:640], cv.COLOR_BGR2GRAY)
    area = cv.resize(area, (64, BOTTOM-TOP), interpolation=cv.INTER_AREA)
    return cv.Sobel(area, cv.CV_32F, 0, 1, ksize=1).clip(-70, 70)


def step(old, new):
    match = cv.matchTemplate(new, old[REACH:-REACH], cv.TM_CCOEFF_NORMED).ravel()
    k = int(match.argmax())
    return abs(k-REACH), float(match[k])


def windows(script):
    for beat in script['beats']:
        params = beat.get('params') or {}
        if beat['action'] == 'scroll' and beat.get('target') == 'chat' and params.get('clipGrid'):
            start = round(beat['t']*60)+script.get('idleFrames', 0)
            yield start, start+round(beat['duration']*60)


def hitches(path, script):
    """Frames where the list stops or jumps in the middle of its travel."""
    film = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 2])
    bad = []
    try:
        for start, end in windows(script):
            film.set(cv.CAP_PROP_POS_FRAMES, start)
            ok, frame = film.read()
            old, speed = profile(frame), []
            for _ in range(start, end):
                ok, frame = film.read()
                if not ok:
                    break
                new = profile(frame)
                moved, sure = step(old, new)
                speed.append(moved if sure > .5 else np.nan)
                old = new
            speed = np.asarray(speed, 'f')
            for k in range(3, len(speed)-3):
                around = np.r_[speed[k-3:k], speed[k+1:k+4]]
                around = around[np.isfinite(around)]
                if len(around) < 4 or not np.isfinite(speed[k]):
                    continue
                usual = float(np.median(around))
                if usual >= 7. and not .45*usual < speed[k] < 1.6*usual:
                    bad.append(start+k+1)
    finally:
        film.release()
    return bad
