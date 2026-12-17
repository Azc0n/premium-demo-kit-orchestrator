"""Find a second or a missing radio icon in the system bar of SystemUI's demo mode.

A take must show Wi-Fi and a battery. After a repeated "enter" the demo mode
sometimes keeps the previous Wi-Fi icon to the left of the new one, or leaves
the battery alone.
"""
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

# The free part of the bar directly left of Wi-Fi, Wi-Fi itself and the battery.
GAP, WIFI, BATTERY = (633, 667), (669, 700), (704, 732)
ROWS = (36, 64)


def relief(strip):
    """Contrast of a glyph against the wallpaper under it, row by row."""
    ground = np.median(strip, axis=1, keepdims=True)
    return float(np.percentile(np.abs(strip-ground), 92))


def duplicated(frame):
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY).astype('f')[slice(*ROWS)]
    left, icon = gray[:, slice(*GAP)], gray[:, slice(*WIFI)]
    if relief(icon) < 12:
        return False
    # Both icons have the same shape. A busy background does not match it.
    score = cv.matchTemplate(gray[:, 625:671], icon, cv.TM_CCOEFF_NORMED).max()
    return bool(score > .86 and relief(left) > .45*relief(icon))


def incomplete(frame):
    """One of the two icons is absent. Both have the same ink on any wallpaper."""
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY).astype('f')[slice(*ROWS)]
    radio, power = (relief(gray[:, slice(*place)]) for place in (WIFI, BATTERY))
    # Below this contrast the bar is fading or the take has no bar at all.
    return max(radio, power) > 40 and min(radio, power) < .5*max(radio, power)


def faulty(frame):
    return duplicated(frame) or incomplete(frame)


def on_screen(serial):
    """Test the live screen of one emulator at the scale of a master."""
    data = subprocess.check_output(['adb', '-s', serial, 'exec-out', 'screencap', '-p'])
    screen = cv.imdecode(np.frombuffer(data, 'u1'), cv.IMREAD_COLOR)
    return faulty(cv.resize(screen[:160], (780, 103), interpolation=cv.INTER_AREA))


def check(out):
    """Raise for a native take with an extra icon on its first or middle frame, or an incomplete bar at rest."""
    for path in sorted(Path(out).glob('*.cut.mov')):
        movie = cv.VideoCapture(str(path))
        try:
            total = int(movie.get(cv.CAP_PROP_FRAME_COUNT))
            for index in (0, total//2):
                movie.set(cv.CAP_PROP_POS_FRAMES, index)
                ok, frame = movie.read()
                # Takes cropped to the lower part of the screen have no bar.
                if ok and index < total and duplicated(frame):
                    raise RuntimeError(f'Duplicated status icon in {path.name}, frame {index}')
                # Only the opening frame is at rest in every scene.
                if ok and not index and incomplete(frame):
                    raise RuntimeError(f'Missing status icon in {path.name}, frame {index}')
        finally:
            movie.release()
