"""Unfold the captured iOS article table with the same optical rim as Android."""
import sys

import cv2 as cv
import numpy as np


def ease(t):
    u = np.clip(t, 0., 1.)
    return u*u*(3.-2.*u)


def reveal(edit, i, f):
    if not 365 <= i < 401:
        return f
    # Track the top border independently of the table's opening radius.
    # The cubic fit to the rule in 26 native exposures is accurate to
    # within one capture pixel. Lock the handoff to the last two samples.
    j = i-401
    top = 838.144 + j*(-29.2668 + j*(-.02656 + j*.00129))
    if i >= 398:
        top = (925., 896., 867.)[i-398] + edit.shifts[str(i)]
    source = edit.still(401)[839:1526, 48:1158]
    h, w = source.shape[:2]
    a, b = max(0, round(top)-14), min(len(f), round(top)+h+12)
    # Clear the underlying rule so it cannot show through the moving lens.
    # The toolbar is a separate native view, sampled from the same editor.
    toolbar = edit.still(299)[1570:]
    f[a:b] = edit.still(401)[796, 10]
    if b > 1570:
        lo = max(a, 1570)
        f[lo:b] = toolbar[lo-1570:b-1570]
    t = i-365
    # The two axes have different spring lengths. Both velocities reach
    # zero relative to the document at the same frame.
    u = min(1., t/35.)
    width = 52. + (w-52.)*(1.-(1.-u)**2.7*(1.+1.52*u))
    height = 52. + (h-52.)*(1.-(1.-u)**3.15*(1.+1.31*u))
    radius = min(width/2., height/2., 24.+145.*(1.-ease((t-11.)/23.)))
    # Leave the key at 35.6 px/frame and match the 29.2 px/frame scroll
    # at contact without reversing in mid-air.
    center = 1724.-328.*(1.-(1.-u)**3.8)-185.59*u**5.5
    cx = 603.
    lo, hi = max(0, int(center-height/2.)-100), min(len(f), int(center+height/2.)+100)
    yy, xx = np.ogrid[lo:hi, :1206]
    dx, dy = xx.astype('f')+.5-cx, yy.astype('f')+.5-center
    x, y = dx*(2./width), dy*(2./height)
    d = np.hypot(np.maximum(abs(dx)+radius-width/2., 0.),
                 np.maximum(abs(dy)+radius-height/2., 0.))-radius
    power = 1.-ease((t-12.)/23.)
    # Android's fourth-order edge refraction. Bias the initial focus
    # towards the second column, then align both columns to the real grid.
    sx = w*.5 + 219.*power + dx*(1.-power*(.22+.14*x**4-.165*y*y))
    sy = h*.5 - 34.*power + dy*(1.-power*(.11+.135*y**4-.138*x*x))
    sy -= max(0., h/2.-34.*power-height*.5*(1.-.245*power)-12.)*ease(
        (t-6.)/8.)*np.maximum(0., -y)**1.4
    lens = cv.remap(source, (sx-.5).astype('f'), (sy-.5).astype('f'),
                    cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    base = f[lo:hi]
    if t < 28:
        defocus = ease(t/8.)*(1.-ease((t-19.)/9.))
        edge = (np.clip(1.-abs(d)/27., 0., 1.)*defocus).astype("f")
        blur = cv.GaussianBlur(base, (47, 47), 7.)
        cv.blendLinear(base, blur, 1.-edge, edge, base)
        dim = edge*.73
        cv.blendLinear(lens, cv.GaussianBlur(lens, (25, 25), 4.), 1.-dim, dim, lens)
    shade = .139*ease(t/6.)*(1.-ease((t-23.)/12.))
    shadow = 1.-shade*np.exp(-np.square(np.maximum(0., d)/36.))
    alpha = (ease(t/3.)*np.clip(.5-d, 0., 1.)).astype("f")
    background = np.uint8(np.rint(base*shadow[..., None]))
    cv.blendLinear(lens, background, alpha, 1.-alpha, base)
    # Keep the toolbar above the reveal. Rejoin its measured translucency
    # as the final rule clears the controls.
    under = f[1570:]
    y = np.arange(1570, len(f), dtype="f")[:, None]
    cover = np.broadcast_to(ease((y-1570.)/93.), under.shape[:2]).copy()
    cv.blendLinear(toolbar, under, cover, 1.-cover, under)
    return f


def article(pipe, work):
    sys.path.insert(0, str(pipe / 'review9/ios17'))
    from replay import JOBS, check
    name = 'rich_formatting'
    job = JOBS[name]
    for rel, digest in job['inputs'].items():
        check(pipe.parent / '.local/review9/ios17' / rel, digest)
    sys.argv = ['render.py', name, job['batch'], job['cut'], '--output', str(work / 'iOS')]
    from render import Cut

    class Article(Cut):
        def hook(self, src, geo, i, pixels):
            return reveal(self, i, super().hook(src, geo, i, pixels))

    Article(name, job['batch'], 'review13').finish()
