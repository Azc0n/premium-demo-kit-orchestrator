# adapted from pipeline/stage2/advanced_chat_management/ios/tools/track_cards.py: reads the half-size old frames
"""Old clip, archive beat: per frame the position (avatar centre, full-res px) and scale of the three flying cards.
Template = the avatar disc of frame 0, searched over scale and position; score = share of template pixels within 18
grey levels (robust to the next card covering a part of it); velocity-predicted search window."""
import sys, numpy as np
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view
SP = sys.argv[1]
FR = "@PROJECT@/pipeline/stage2/advanced_chat_management/ios/frames/old"
class _Frames:
    def __getitem__(self, n):
        return np.asarray(Image.open(f"{FR}/o{n:03d}.jpg").convert("RGB").resize((1170, 1756), Image.BILINEAR))
F = _Frames()
def gray(a):
    return (a[..., 0].astype(np.float32) * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114)
cent = {"pizza": (109.5, 891.5), "sticky": (119.5, 1120.5), "shop": (119.5, 1349.5)}
R = 78
_tc = {}
def template(k, s):
    key = (k, round(s, 4))
    if key in _tc:
        return _tc[key]
    cx, cy = cent[k]
    x0, y0 = int(round(cx - R)), int(round(cy - R))
    t = Image.fromarray(np.asarray(F[0][y0:y0 + 2 * R, x0:x0 + 2 * R]))
    n = max(8, int(round(2 * R * s)))
    g = gray(np.asarray(t.resize((n, n), Image.LANCZOS)))
    yy, xx = np.mgrid[0:n, 0:n]
    mask = ((xx - (n - 1) / 2.0) ** 2 + (yy - (n - 1) / 2.0) ** 2) <= (n / 2.0 - 1) ** 2
    _tc[key] = (g, mask, n)
    return _tc[key]
def match(frame, k, s, px, py, rad, step=1):
    g, mask, n = template(k, s)
    x0 = int(round(px - n / 2.0)) - rad; y0 = int(round(py - n / 2.0)) - rad
    x0c, y0c = max(0, x0), max(0, y0)
    reg = frame[y0c:y0 + n + 2 * rad, x0c:x0 + n + 2 * rad]
    if reg.shape[0] < n or reg.shape[1] < n:
        return None
    win = sliding_window_view(reg, (n, n))[::step, ::step]
    d = (np.abs(win - g)[..., mask] < 18).mean(axis=-1)
    iy, ix = np.unravel_index(np.argmax(d), d.shape)
    return float(d[iy, ix]), x0c + ix * step + n / 2.0, y0c + iy * step + n / 2.0
A, B = 28, 72
res = {k: {} for k in cent}
state = {k: (cent[k][0], cent[k][1], 1.0) for k in cent}
vel = {k: (0.0, 0.0) for k in cent}
for n in range(A, B):
    fr = gray(np.asarray(F[n]))
    out = []
    for k in cent:
        px, py, ps = state[k]
        qx, qy = px + vel[k][0], py + vel[k][1]
        best = None
        for s in np.arange(max(0.3, ps - 0.08), min(1.02, ps + 0.03) + 1e-6, 0.02):
            m = match(fr, k, s, qx, qy, 30, 3)
            if m and (best is None or m[0] > best[0]):
                best = (m[0], m[1], m[2], s)
        b2 = None
        for s in np.arange(best[3] - 0.02, best[3] + 0.0201, 0.005):
            m = match(fr, k, s, best[1], best[2], 4, 1)
            if m and (b2 is None or m[0] > b2[0]):
                b2 = (m[0], m[1], m[2], s)
        res[k][n] = b2
        if b2[0] > 0.45:
            vel[k] = (b2[1] - px, b2[2] - py)
            state[k] = (b2[1], b2[2], b2[3])
        out.append("%s x%.0f y%.0f s%.3f q%.2f" % (k[:2], b2[1], b2[2], b2[3], b2[0]))
    print(n, " | ".join(out), flush=True)
np.save(SP + "/cards.npy", np.array([[res[k][n] for n in range(A, B)] for k in cent]))
