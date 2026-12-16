"""Replay the clock from a second, longer microphone hold on the same device."""
import cv2 as cv
import numpy as np
from common import read, soft


def clock(path):
    # The simulator attaches to the audio device after part of the hold.
    # Take the running clock starting at zero, without its startup delay.
    slots = read(path / 'slots.json')
    frames = {slots[j] for j in range(364, 438)}
    v = cv.VideoCapture(str(path / 'source/take.raw.mp4'), cv.CAP_FFMPEG,
                        [cv.CAP_PROP_N_THREADS, 1])
    digits = {}
    try:
        for index in range(max(frames)+1):
            if not v.grab():
                raise ValueError('Missing capture of the voice timer')
            if index not in frames:
                continue
            pixels = v.retrieve()[1][1691:1766, 120:294, ::-1].astype('f')
            # Only transfer the ink, retaining the live recording light,
            # glass, wallpaper and moving mic button of the main take.
            bg = np.maximum(pixels[:7].mean(0), pixels[-7:].mean(0))
            digits[index] = np.clip(pixels/np.maximum(1., bg), 0., 1.)
    finally:
        v.release()
    return [digits[slots[i+47]] for i in range(317, 391)]


def apply(dial, i, f, left=None, opacity=1.):
    pixels = dial[min(i, 390)-317]
    if left is None:
        # Register to the first zero while the input reaches its final width.
        left = 112 + np.flatnonzero(f[1704:1746,112:170,1].min(0) < 95)[0] - 9
    patch = f[1691:1766, left:left+pixels.shape[1]]
    y, x = np.ogrid[:75, :pixels.shape[1]]
    t = (y[...,None]-2.5)/69.
    bg = patch[:6].mean(0)*(1.-t) + patch[-6:].mean(0)*t
    alpha = (soft(np.minimum(y,74-y)/8.)*soft(np.minimum(x,173-x)/5.))[...,None]
    target = bg * (1. + opacity*(pixels-1.))
    patch[:] = np.rint(patch+(target-patch)*alpha).clip(0,255).astype('uint8')
