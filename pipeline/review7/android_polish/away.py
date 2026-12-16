"""Local Android Night-chat palette. Keep the AVD's native glyphs and pixels."""
import numpy as np


def violet(frame, index):
    # Apply the color change before BT.709 encoding. In the same decoded
    # preview as the reference, the target interior is RGB 102,100,233.
    out = frame.copy()
    if 92 <= index <= 250:
        region = out[852:1149]
        r, g, b = np.moveaxis(region.astype('f'), 2, 0)
        y, x = np.where((g-r > 101) & (b-r > 139) & (b-g > 21) &
                        ~((np.arange(297)[:,None] > 213) & (np.arange(780)>674)))
        if x.size:
            x0 = int(x.min())
            y0 = int(y.min()) + 852
            xa, ya = max(0, x0-6), y0-5
            xb, yb = min(780, x0+350), min(1170, y0+73)
            tile = out[ya:yb, xa:xb]
            recolor(tile, (102., 109., 241.), (x0-xa, y0-ya))
    recolor(out[1065:1153,677:769], (128., 133., 244.))
    return out


def recolor(tile, target, origin=None):
    # A 50% transparent edge in the source should remain 50% transparent.
    # Extract the cyan contribution without disturbing the neutral controls
    # or the underlying wallpaper. Preserve the original text coverage.
    src = tile.astype('f')
    r, g, b = np.moveaxis(src, 2, 0)
    strength = np.clip(np.minimum((g-r)/131., (b-r)/178.), 0., 1.)
    support = np.clip((g-r-3.)/13., 0., 1.) * np.clip((b-r-6.)/18., 0., 1.)
    strength *= support
    src_color = np.float32([38., 169., 216.])
    dst_color = np.float32(target)
    new = src + strength[:,:,None] * (dst_color-src_color)
    if origin is not None:
        x0,y0 = origin
        # The 9:41 and double check are softer than the white message.
        # Retain the exact native clock, positions and edge coverage.
        for l, end, old, new_ink in (
            (226, 282, (204, 243, 253), (184, 188, 255)),
            (282, 324, (205, 240, 248), (206, 214, 259))
        ):
            slot = np.s_[y0+20:y0+55, x0+l:x0+end]
            coverage = np.clip((r[slot]-38.) / (old[0]-38.), 0., 1.)[:,:,None]
            delta = (1.-coverage)*(dst_color-src_color) + coverage*(np.float32(new_ink)-np.float32(old))
            new[slot] = src[slot] + delta
    tile[:] = np.uint8(.5 + np.clip(new, 0., 255.))
