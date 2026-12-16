"""Separate native view motion from navigation, history and video playback."""
import sys

import cv2 as cv
import numpy as np


def curve():
    # Native centres and radius at the two rest poses in 3× capture pixels.
    # A longer deceleration turns the path nearly vertical at the chat button.
    t = np.linspace(0., 1., 32)
    u = t*t*(3.-2.*t) + 1.76*t*t*(1.-t)**2
    v = 1.-u
    x = 132.34*v**3 + 3.*535.*v*v*u + 3.*898.*v*u*u + 1091.5*u**3
    y = 1052.5*v**3 + 3.*1047.*v*v*u + 3.*863.*v*u*u + 262.*u**3
    radius = 58.5 + 54.7*(.4*v + .6*(y-262.)/790.5)
    path = np.column_stack((x, y, radius))
    # Match the first unchanged exposure at f149. The unadjusted path
    # would slow too early, then accelerate for one refresh on contact.
    k = np.clip((np.arange(len(t))-16.)/12., 0., 1.)
    path += (k*k*(3.-2.*k))[:, None] * (np.asarray([1080.8, 282.95, 58.6])-path[28])
    return np.float32(path)


def portrait(pipe, work):
    import build
    import portrait_flight
    # Recover the moving surfaces with the two native backing views. Keep the
    # original expression at every refresh, including the three last poses
    # already registered to the glass well on the actual navigation bar.
    portrait_flight.TARGET = curve()
    build.replay('animated_userpics', work / 'iOS')


def settle(edit, i, f):
    if 282 <= i <= 288:
        # The handoff from the selected File row has finished. Continue its
        # horizontal velocity on a single eased path up to the resting cell.
        # Values are measured from the caption + file glyph in the 3× take.
        residual = (45., 34., 24., 14., 9., 4., 0.)[i-282]
        shift = residual - 58.*((289.-i)/8.)**2.14
        y, x = np.ogrid[1178:1639, 343:1206]
        weight = np.clip((y-1186.)/9., 0., 1.) * np.clip((x-348.)/14., 0., 1.)
        # Only move the file. Keep the wallpaper and uncovered quote in place.
        roi = f[1178:1639, 343:]
        green = roi[..., 1].astype('f')-roi[..., 2]
        raw = np.uint8(green > 25.)
        border = max(cv.findContours(raw, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0],
                     key=cv.contourArea)
        matte = np.zeros_like(raw)
        cv.drawContours(matte, [border], 0, 1, cv.FILLED)
        weight *= cv.GaussianBlur(cv.dilate(matte, np.ones((9, 9), 'u1')).astype('f'),
                                  (7, 7), 1.1)
        dx = (x-shift*weight).astype('f')
        roi[:] = cv.remap(f, dx, np.broadcast_to(y.astype('f'), dx.shape), cv.INTER_CUBIC,
                          borderMode=cv.BORDER_REPLICATE)
    elif 290 <= i <= 305:
        # The flying layer is at rest on f289. Its native replacement is
        # 17 px too low on f290, followed by a second snap-back over 16
        # frames. Keep its true rest pose from the same simulator. The top
        # edge of this crop sits strictly below the incoming bubble's tail.
        area = np.s_[1188:1645, 395:]
        f[area] = edit.still(312)[area]


def upload(pipe, work):
    sys.path.insert(0, str(pipe / 'review11/ios'))
    import bottom
    original = bottom.upload

    def adjusted(edit, i, frame):
        settle(edit, i, frame)
        return original(edit, i, frame)

    bottom.upload = adjusted
    sys.argv = ['bottom.py', '--render', 'more_upload', '--work', str(work / 'upload'),
                '--out', str(work / 'iOS')]
    bottom.main()
