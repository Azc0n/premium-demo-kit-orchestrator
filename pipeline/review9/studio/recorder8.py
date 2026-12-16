"""Separate the two labels while the voice composer changes its width."""
import numpy as np
import cv2 as cv
from common import blit, soft

# Left rim positions from the moving glass field in the selected iOS take.
OPEN = (160, 145, 134, 122, 108, 92, 77, 65, 53, 46, 38, 35, 33)
CLOSE = (32, 38, 51, 73, 98, 114, 127, 136, 143, 147, 151)


def field(img, x):
    rect = img[1691:1766, x + 24:x + 283]
    a = rect[:6].mean(0, dtype='f')
    b = rect[-6:].mean(0, dtype='f')
    # The unoccupied slices above and below the lettering retain the
    # changing tint of the real keyboard material under the label.
    t = (np.arange(75, dtype='f')[:, None, None] - 2.5) / 69.
    return rect, a + t * (b - a)


def voice(still, i, frame, dial):
    import dial9
    if 327 <= i <= 393:
        dial9.apply(dial, i, frame)
        return frame
    if 314 <= i <= 326:
        left = OPEN[i - 314]
        if i <= 316:
            ref, x, opacity = 313, 162, soft((316.25 - i) / 3.25)
        else:
            ref, x, opacity = 327, 31, soft((i - 316.25) / 6.75)
    elif 394 <= i <= 404:
        left = CLOSE[i - 394]
        if i <= 398:
            ref, x, opacity = 393, 25, soft((398.3 - i) / 5.3)
        else:
            ref, x, opacity = 410, 160, soft((i - 398.3) / 5.7)
    else:
        return frame
    captured, tint = field(still(ref), x)
    patch, live = field(frame, left)
    y, x = np.ogrid[:75, :259]
    blend = soft(np.minimum(y, 74 - y) / 9.) * soft(np.minimum(x, 258 - x) / 9.)
    blit(patch, live + opacity * (captured - tint), blend)
    if 317 <= i <= 398:
        dial9.apply(dial, i, frame, left+96, opacity)
    return frame


def bakery(still, i, f):
    # Split the two messages from the centre, as in the recorded tail. The
    # first native offset put both bubbles a full refresh ahead for one tick.
    if not 239 <= i <= 242:
        return f
    dx = (3, 9, 24, 61)[i - 239]
    distance = (4, 12, 31, 79)[i - 239]
    # Both layers come from the moment before the gesture. The empty edges
    # are the wallpaper visible before the send and after the messages clear.
    base = still(237)
    tint = still(0)
    outgoing = base[1328:1442, 648:1201]
    mask = soft((outgoing[:, :, 1].astype('f') - 41.) / 32.)
    back = f[1328:1442]
    back[:, 648:780] = still(244)[1328:1442, 648:780]
    back[:, 1060:] = still(255)[1328:1442, 1060:]
    start = 648 + dx
    width = min(1206 - start, outgoing.shape[1])
    blit(back[:, start:start + width], outgoing[:, :width], mask[:, :width])
    y = slice(1445, 1632)
    paper = tint[y, :745]
    layer = base[y, :745]
    difference = np.max(np.abs(paper.astype('f') - layer), axis=2)
    opacity = soft((difference - 3.) / 9.)
    shape = cv.morphologyEx(np.uint8(difference > 15.), cv.MORPH_CLOSE,
                            np.ones((9, 9), 'uint8'))
    contours = cv.findContours(shape, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
    cv.drawContours(shape, [max(contours, key=cv.contourArea)], 0, 1, -1)
    opacity[shape != 0] = 1.
    row = f[y, :745]
    row[:] = paper
    blit(row[:, :-distance], layer[:, distance:], opacity[:, distance:])
    return f


def greeting(i, f):
    """Recover missed phases from Crocosaurus/005 at the filmed card transform."""
    # The display refreshes 392–398 have the same sticker phase. The next
    # samples jump directly from 87 to 90. A shorter hold occurs at the exit.
    geometry = {
        87: (86, 378, 885, 450),
        88: (87, 378, 885, 450),
        89: (90, 378, 885, 450),
        92: (91, 394, 894, 419),
        93: (92, 409, 903, 388),
        94: (93, 427, 913, 352),
    }
    if i not in geometry:
        return f
    from common import PROJ
    from rlottie_python import LottieAnimation
    import hashlib
    source = PROJ / 'pipeline/clips/greeting_message/assets/hi-dino.tgs'
    if hashlib.sha256(source.read_bytes()).hexdigest() != '15da76729418300a5bf990a4366e0a604735423ce74f07b2f6a70e752fc3e69a':
        raise ValueError('Changed greeting sticker')
    current, x, y, size = geometry[i]
    take = f[y:y + size, x:x + size]
    movie = LottieAnimation.from_tgs(str(source))
    orig, target = [np.asarray(movie.render_pillow_frame(t, width=size, height=size))
                    for t in (current, i)]
    # The screen recording already includes its display primaries and the opacity
    # of the departing card. Sample each flat fill from inside the filmed shape.
    def index(rgba):
        return rgba[:, :, :3].astype('int32') @ np.int32([65536, 256, 1])
    key, dest = index(orig), index(target)
    opaque = orig[:, :, 3] == 255
    colours, amount = np.unique(key[opaque], return_counts=True)
    left, right = take[:, :11].mean(1), take[:, -11:].mean(1)
    factor = np.linspace(0, 1, size, dtype='f')[None, :, None]
    back = (1 - factor) * left[:, None, :] + factor * right[:, None, :]
    back = cv.GaussianBlur(np.float32(back), (1, 21), 6.)
    layer = np.float32(target[:, :, :3])
    for value in colours[amount >= 23]:
        region = (key == value) & opaque
        inner = cv.erode(np.uint8(region), np.ones((5, 5), 'uint8')) > 0
        ink = np.median(take[inner if inner.sum() > 5 else region], axis=0)
        layer[dest == value] = ink
    alpha = np.float32(target[:, :, 3:]) / 255.
    result = cv.GaussianBlur(layer * alpha + back * (1. - alpha), (5, 5), .69)
    bounds = np.maximum(orig[:, :, 3], target[:, :, 3])
    area = cv.dilate(bounds, np.ones((15, 15), 'uint8'))
    matte = cv.GaussianBlur(area, (9, 9), 2.).astype('f') / 255.
    blit(take, result, matte)
    return f
