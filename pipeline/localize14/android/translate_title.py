"""Roll complete native translation labels, keeping the live toolbar stationary."""
import cv2 as cv
import numpy as np

# The AVD's animated spans finish at different times depending on the
# common substring of each pair. Sample both runs away from that interval.
ROLLS = ((90, 88, 120), (297, 296, 327))
# The chat slides away from the channel in these frames, settled at the last one.
BACK = (513, 534)
# Interior of the native control up to the options button. The incoming
# and outgoing labels both use this space, including the translated icon.
BAND = np.s_[218:277, 70:683]


def separate(control):
    """Split the recorded ink from the current glass and its moving tint."""
    p = control.astype('f')
    # Interpolate the glass immediately above and below the title. Keep
    # the actual pixels elsewhere, including the animated progress tint.
    y = np.arange(len(p), dtype='f')[:, None, None]
    t = np.clip((y - 6.) / 49., 0., 1.)
    paper = p[5:8].mean(0) * (1. - t) + p[54:57].mean(0) * t
    inside = (y[..., 0] > 7) & (y[..., 0] < 51)
    glyph = (paper[..., 0] - p[..., 0] > 13.) & inside
    core = cv.dilate(glyph.astype('uint8'), np.ones((5, 5), 'uint8'))
    ink = (p - paper) * core[..., None]
    return paper, ink


def returned(edit, i, frame):
    """Show one label on the channel page while it comes back.

    The client switches the label to the original language during the slide.
    Where both phrases share letters, the tail of the longer one lingers over
    the shorter one. The page itself stays in place under the leaving chat.
    """
    from channel_push import wall
    if not BACK[0] <= i < BACK[1]:
        return
    edge = min(BAND[1].stop, wall(frame)-2) - BAND[1].start
    if edge < 24:
        return
    _, settled = separate(edit.still(BACK[1])[BAND])
    current = frame[BAND][:, :edge].astype('f')
    paper, mixed = separate(current)
    settled = settled[:, :edge]
    used = np.flatnonzero(((settled[..., 0] < -13) | (mixed[..., 0] < -13)).any(0))
    if not len(used):
        return
    col = np.arange(edge)
    side = np.clip(np.minimum(col-used[0]+12, used[-1]+12-col)/8., 0., 1.)
    row = np.arange(len(current))
    side = side*np.clip(np.minimum(row-4, len(current)-2-row)/2., 0., 1.)[:, None]
    current += (paper+settled-current)*side[..., None]
    frame[BAND][:, :edge] = np.uint8(np.clip(current+.5, 0., 255.))


def title(edit, i, frame):
    for start, first, last in ROLLS:
        if not start <= i < last:
            continue
        # Keep the original 12-frame easing and 59-pixel distance. Never
        # move a rectangular patch of glass with the letters. Continue to
        # suppress the underlying span animation until the clean endpoint.
        a, b = [separate(edit.still(n)[BAND])[1] for n in (first, last)]
        # The last ghost spans are fainter than normal antialiasing. Clear
        # their entire measured range, including descenders in RTL scripts.
        current = frame[BAND].astype('f')
        paper, _ = separate(current)
        support = ((a[..., 0] < -32) | (b[..., 0] < -32)).any(0)
        x = np.flatnonzero(support)
        if not len(x) or x[0] < 12 or x[-1] >= len(support)-12:
            raise ValueError(('translation label outside control', edit.code, i))
        row, col = np.ogrid[:len(current), :len(support)]
        horizontal = np.minimum(col - x[0] + 32, x[-1] + 32 - col)
        vertical = np.minimum(row - 4, len(current) - 2 - row)
        mix = np.clip(np.minimum(horizontal / 8., vertical / 2.), 0., 1.)
        glass = current + (paper - current) * mix[..., None]
        t = min(1., max(0., (i - start - .5) / 12.))
        t = t*t*(3. - 2.*t)
        h = len(a)
        dy = round(h*t)
        run = np.vstack((a, b))[dy:dy+h]
        distance = np.arange(h, dtype='f')
        fade = (np.minimum(distance, distance[::-1]) / 13.).clip(0., 1.)
        opacity = 1. - np.sin(np.pi*t)**.67 * (1. - fade)
        frame[BAND] = np.uint8(np.clip(glass + run * opacity[:, None, None] + .5, 0., 255.))
        return
