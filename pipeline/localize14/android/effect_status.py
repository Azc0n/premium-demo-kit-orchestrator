"""Register the Android clock and radio fade to the native picker dismissal."""
import cv2 as cv
import numpy as np


class StatusReturn:
    # The status window is composited by the emulator separately. The first
    # system glyphs can switch on several display ticks after the chat.
    marks = (slice(43, 139), slice(657, 733))

    def __init__(self, source):
        v = cv.VideoCapture(str(source), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
        try:
            if (v.get(3), v.get(4)) != (780, 1170):
                raise ValueError('Unexpected effects viewport')
            v.set(cv.CAP_PROP_POS_FRAMES, 615)
            self.ink = {}
            for i in range(615, 636):
                ok, frame = v.read()
                if not ok:
                    raise ValueError('Incomplete dismissal')
                for x in self.marks:
                    if x.start in self.ink:
                        continue
                    crop = frame[30:70, x, ::-1].astype('f')
                    luma = crop.mean(2)
                    energy = np.mean((luma-cv.GaussianBlur(luma, (11,11), 2.2))**2)
                    if energy > 16 and i > 615:
                        # Consecutive captures share the wallpaper. Only the
                        # positive change under the white type belongs to
                        # the newly visible system layer.
                        diff = crop - previous[30:70, x, ::-1]
                        self.ink[x.start] = (i, np.maximum(diff, 0))
                if len(self.ink) == 2:
                    break
                previous = frame
        finally:
            v.release()
        if len(self.ink) != 2:
            raise ValueError('Clock or signal did not return after effects')

    def __call__(self, src, geo, i, frame):
        if 616 <= i <= 635:
            for x in self.marks:
                end, ink = self.ink[x.start]
                if i >= end:
                    continue
                u = min(1., (i-615.) / (end-615.))
                roi = frame[30:70,x]
                roi[:] = np.rint(roi+u*u*(3-2*u)*ink).clip(0,255).astype('u1')
        return frame
