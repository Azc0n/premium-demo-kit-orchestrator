"""The call uses the AVD take with a continuous speaker lease."""
from pathlib import Path
import os
import cv2 as cv
import numpy as np

CUT=762


def recording(e,i,f):
    if i==CUT:
        movie=Path(os.environ['ANDROID_PROJECT'])/'.local/review8/droid13/fresh-20261215-002557-5588/status-group/emoji_status.android.en.cut.mov'
        e.status_source=type(e.src)(str(movie))
        e.status_ticks=iter(e.status_source.frames(e.geo.crop,CUT,1169-CUT))
    return next(e.status_ticks)


def banner(e,i,f,top):
    # Telegram removes the Voice Chat banner before the call has finished
    # covering it. Keep the recorded floating surface in place while the
    # sheet is moving so Monica's name is never overprinted on the title.
    if 208<top and i>=895:
        y=min(top-1,354)
        if y<=209:return f
        src=e.room[894-886]
        level=(.686+top*.00027)/(.686+427.*.00027)
        f[209:y]=cv.convertScaleAbs(src[209:y],alpha=level)
    return f
