"""Keep the Android payment dialog and both touches in one measured coordinate system."""

from dataclasses import dataclass

import cv2 as cv
import numpy as np


SCALE = 780 / 402


@dataclass(frozen=True)
class Sheet:
    card: tuple
    balance: tuple
    check: tuple
    lift: int


def measure(frame):
    """Measure the settled, checked dialog before the tap overlay is rendered."""
    # The card has an opaque white surface over the dim native wallpaper.
    mask = (frame[310:1090, :, 1] > 206).astype('uint8')
    contours, _ = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cards = [(x, y+310, w, h) for x, y, w, h in map(cv.boundingRect, contours)
             if w > 620 and h > 350]
    if len(cards) != 1:
        raise ValueError(('payment dialog', cards))
    left, top, width, height = cards[0]
    if abs(left+width/2-390) > 2 or abs(top+height/2-731) > 3:
        raise ValueError(('unexpected native payment geometry', cards))

    # The checked square moves with the description, not with the last
    # line of buttons. In RTL its position is on the opposite edge.
    body = frame[top:top+height, left:left+width].astype('int16')
    b, g, r = cv.split(body)
    blue = np.uint8((b-r > 89) & (g > 100) & (r < 138) & (b > 175))
    stats = cv.connectedComponentsWithStats(blue)[2][1:]
    checks = [(float(left+x+w/2), float(top+y+h/2)) for x, y, w, h, n in stats
              if 28 <= w <= 45 and 25 <= h <= 45 and n > 490]
    if len(checks) != 1:
        raise ValueError(('payment checkbox', checks))

    # The balance pill is also localised. Its dark blue fill is distinct
    # from both the gray header and the green wallpaper below it.
    b, g, r = cv.split(frame[110:280].astype('int16'))
    fill = (b-r > 8) & (r < 58) & (r > 26) & (g > 37) & (g < 65)
    ys = np.flatnonzero(fill[:, 330:460].sum(1) > 65)
    if not ys.size or not 88 <= ys[-1]-ys[0]+1 <= 142:
        raise ValueError(('balance height', ys.size))
    cy = int((ys[0]+ys[-1])//2)
    xs = np.flatnonzero(fill[cy-15:cy+15].sum(0) > 15)
    if xs.size < 200 or abs(int(xs[0]+xs[-1])-779) > 4:
        raise ValueError(('balance width', xs.size))
    x = round((int(xs[0])+779-int(xs[-1]))/2)
    h = int(ys[-1]-ys[0]+1)
    balance = (x, int(110+ys[0]), 780-2*x, h)

    # Preserve the English resting point, allowing extra lines to extend
    # downward so the balance and header cannot cover the dialog title.
    lift = min(146, top-(220+h+31))
    if lift < 0 or top+height-lift > 967:
        raise ValueError(('payment clearance', cards, balance))
    return Sheet(cards[0], balance, checks[0], lift)


def prepare(e):
    # Tap scheduling happens before the edit callback. Part C keeps the
    # composition frame numbers on the checkout interval.
    path = e.out / 'message_privacy.android.enC.cut.mov'
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        cap.set(cv.CAP_PROP_POS_FRAMES, 674)
        valid, frame = cap.read()
        if not valid or frame.shape != (1170, 780, 3):
            raise ValueError(f'Cannot measure checkout in {path}')
        e.sheet = measure(frame)
    finally:
        cap.release()
    sx, sy = e.sheet.check
    e.taps.insert(4, dict(t=10.5, x=sx/SCALE, y=sy/SCALE, kind='tap'))
    for tap in e.taps[4:6]:
        # The second point is the captured native action center. It can
        # be a separate centered row, or the left or right inline action.
        tap['y'] -= e.sheet.lift/SCALE
    print('CHECKOUT', e.code, e.sheet, flush=True)


def receipts(e):
    """Colour both charge labels in the exposures that carry them into the chat."""
    if getattr(e, 'receipts_ready', False):
        return
    import r8pay
    # The measurements read the native dark fills. Keep them cached first.
    r8pay.receipt(e, True)
    r8pay.receipt(e, False)
    r8pay.back(e)
    e.prefetch([686, 838, 839])
    for i in (686, 838):
        e.samples[i] = service_glass(e.still(i).copy(), i)
    type(e).still.cache_clear()
    e.receipts_ready = True


def draw(e, i, frame):
    """Use the original transition clock with the complete native surfaces."""
    from r8pay import ease, draw as blend, panel, send, status_matte
    from r8stars import fly

    enter = ease((i-585)/9)
    leave = ease((i-675)/10)
    u = enter*(1-leave)
    receipts(e)
    base = e.still(584).copy() if i <= 675 else send(e, i, frame, True)
    # Defocus the lock behind the sheet while keeping system chrome live.
    strength = ease((i-585)/2.5)*(1-ease((i-679)/4))
    if strength > 0:
        roi = base[351:892, 102:680]
        tiny = cv.resize(roi, (13, 12), interpolation=cv.INTER_AREA)
        soft = cv.resize(tiny, (578, 541), interpolation=cv.INTER_CUBIC)
        yy, xx = np.ogrid[:541, :578]
        edge = np.minimum(np.minimum(yy, 540-yy), np.minimum(xx, 577-xx))
        blend(roi, cv.GaussianBlur(soft, (9, 9), 3), strength*np.clip(edge/46, 0, 1).astype('f'))
    shade = 1-.595*u
    rear = cv.convertScaleAbs(base, alpha=shade)
    if shade < .71:
        for region, amount in status_matte(e):
            area = rear[region]
            area[:] = np.clip(.5+area+(246.-63.*shade)*amount, 0, 255).astype('u1')

    x, y, w, h = e.sheet.balance
    balance = e.still(600)[y:y+h, x:x+w].astype('f')
    cover = np.clip((balance.max(2)-66)/24, 0, 1)[..., None]
    tone = cv.GaussianBlur(rear[220:220+h, x:x+w], (0, 0), 15)*.12+np.float32([31, 37, 47])
    chip = np.uint8(.5+tone+(balance-tone)*cover)
    panel(rear, chip, 390., 220+h/2+9*(1-u), .945+.055*u, h/2, u)

    x, y, w, h = e.sheet.card
    source = e.still(600) if i < 597 else e.still(674) if i > 674 else frame
    plate = source[y:y+h, x:x+w]
    center = y+h/2-e.sheet.lift
    scale = 1-(1-enter)*.085-leave*.045
    panel(rear, plate, x+w/2, center+23*(1-enter)+12*leave,
          scale, 38., ease((i-586)/7)*(1-leave))
    if i >= 684:
        fly(rear, i-684, 81)
    return rear


def animate_lock(e, i, frame):
    """Play Telegram's native lock artwork as soon as the chat comes forward."""
    if not hasattr(e, 'message_lock'):
        from pathlib import Path
        from rlottie_python import LottieAnimation
        raw = Path(__file__).resolve().parents[3]/'clients/android/TMessagesProj/src/main/res/raw'
        animation = LottieAnimation.from_file(str(raw/'large_message_lock.json'))
        band = frame[440:687, 268:512]
        white = np.uint8(band.min(2) > 200)
        contours, _ = cv.findContours(white, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
        icons = [(x+268, y+440) for x, y, w, h in map(cv.boundingRect, contours)
                 if 124 <= w <= 132 and 125 <= h <= 134]
        if len(icons) != 1:
            raise ValueError(('message lock', icons))
        x, y = icons[0]
        # Keep the native white speech bubble. The shackle is a transparent
        # cutout in the original animation and inherits the local green tint.
        color = np.median(frame[y+59:y+79, x+50:x+78], axis=(0, 1))
        e.message_lock = animation, x, y, color.astype('f')
    animation, x, y, color = e.message_lock
    icon = np.asarray(animation.render_pillow_frame(i-91, width=464, height=464))
    layer = cv.resize(icon[:, :, 3], (232, 232), interpolation=cv.INTER_AREA)
    alpha = layer[56:184, 52:180].astype('f')/255.
    yy, xx = np.ogrid[:128, :128]
    inside = (xx-63.5)**2+(yy-57.5)**2 < 55**2
    frame[y:y+128, x:x+128][inside] = np.uint8(.5+color+(255.-color)*alpha[inside, None])
    return frame


def empty_composer(e, i, frame):
    # The second send can leave its multiline AI glyph behind and fade
    # the placeholder twice. Keep the earlier single-line, empty state of
    # this very same chat under both bursts of stars.
    region = np.s_[1078:1141, 31:588]
    if i <= 960:
        clean = e.still(530)[region]
        frame[region] = clean
        if i == 960:
            e.clean_exit = service_glass(frame.copy(), i)
    elif hasattr(e, 'clean_exit'):
        # The transition holds C@960. Correct the outgoing face before
        # projection so the smiley remains attached to the rotating plane.
        from process import film
        progress = film.ease_cubic_bezier(.42, 0., .58, 1., (i-960)/29.)
        frame = film.cube_frame(e.clean_exit, e.still(0), progress, 'right')
    return frame


def _chat_header(frame, amount):
    """Diffuse the chat behind the fixed header, excluding every control."""
    # Sample only the wallpaper and the chat moving across it. A single
    # kernel across the whole band keeps the date from peeking through
    # directly above the title or the gaps next to the avatar.
    h = 242
    y, x = np.ogrid[:h, :780]
    dx = np.minimum(np.abs(x-56), np.abs(x-724))
    dx = np.minimum(dx, np.maximum(0, np.abs(x-390)-234))
    aperture = np.clip((np.hypot(dx, y-155)-46.)/3., 0., 1.)
    tile = frame[:h]
    rgb = tile.astype('f')
    r, g, b = rgb.transpose(2, 0, 1)
    # Protect both the white and dark clock variants. The same mask
    # excludes the travelling stars and their warm highlights.
    system = (y < 80) & ((x < 160) | (x > 610))
    foreground = (system & ((g < 157) | (g > 240))) | (r > g+5)
    aperture[cv.dilate(foreground.astype('u1'), np.ones((5, 5), 'u1')) > 0] = 0.
    weight = aperture.astype('f')[:, :, None]
    data = np.concatenate((rgb*weight, weight), axis=2)
    low = cv.resize(data, (130, 40), interpolation=cv.INTER_AREA)
    blurred = cv.resize(cv.GaussianBlur(low, (0, 0), 1.6), (780, h))
    support = blurred[:, :, 3:]
    tint = blurred[:, :, :3] / np.maximum(.005, support)
    a = np.clip((235.-y)/96., 0., 1.).astype('f')[:, :, None]
    mix = amount * weight * (a*a*(3.-2.*a)) * np.clip(support/.35, 0., 1.)
    tile[:] = np.clip(rgb + mix*(tint-rgb)+.5, 0., 255.)


# Opacity of the paired iOS service plate in each channel, as a share of the
# wallpaper around it. The native Android plate dims all three to the second.
PLATE = np.float32([.73, .885, .64])
NATIVE = .605


def _paid_material(roi, mask, amount):
    """Keep native white glyphs over the paired scene's darker green glass."""
    # Measure the actual local gradient. On a long scroll the green end
    # switches sides, so a fixed tint or a horizontal ramp would jump.
    pix = roi.astype('f')
    h, w = mask.shape
    weight = mask.astype('f')[:, :, None]
    size = (max(2, w//14), max(2, h//12))
    low = cv.resize(np.concatenate((pix*weight, weight), axis=2),
                    size, interpolation=cv.INTER_AREA)
    soft = cv.resize(cv.GaussianBlur(low, (0, 0), 1.3), (w, h))
    surface = soft[:, :, :3]/np.maximum(.001, soft[:, :, 3:])
    # The text is light, with antialiased edges. Estimate its opacity
    # against the uncontaminated plate and keep its individual strokes.
    ink = np.clip((pix[:, :, 2]-surface[:, :, 2]-3.) /
                  np.maximum(1., 248.-surface[:, :, 2]), 0., 1.)
    outline = cv.morphologyEx(weight[:, :, 0], cv.MORPH_CLOSE,
                              np.ones((5, 5), 'u1'), borderType=cv.BORDER_CONSTANT,
                              borderValue=0)
    interior = np.maximum(outline, weight[:, :, 0])
    # At the rounded exterior, estimate subpixel coverage against the
    # lighter wallpaper. Avoid drawing any rectangle past the curve.
    near = cv.dilate(interior, np.ones((3, 3), 'u1'))
    green = surface[:, :, 1]
    edge = np.clip((209.-pix[:, :, 1])/np.maximum(1., 209.-green), 0., 1.)
    coverage = np.maximum(interior*(1.-ink), (near-interior)*edge*(1.-ink))
    # Telegram retires the dark pressed fill in one step after each
    # send. Both native fills map to the same material before the stars
    # are overlaid. Their lettering and geometry stay in the source.
    level = float(np.median(green[mask]))
    normalized = surface * np.clip(117./max(level, 1.), 1., 1.73)
    target = np.clip(normalized/NATIVE*PLATE, 0., 255.)
    roi[:] = np.clip(pix+(target-surface)*(amount*coverage)[:, :, None]+.5, 0., 255.)


def service_glass(frame, i):
    """Restrict the material to the native date and one/two-line payment messages."""
    if not 680 <= i <= 960:
        return frame
    _chat_header(frame, min(1., (i-679)/9.))
    from effect_glass import _glass
    # Track the native fill of both receipts from arrival to scroll-out.
    strip = frame[160:1065]
    r, g, b = cv.split(strip.astype('i2'))
    service = ((g>53) & (g<158) & (g-r>-7) & (g-b>8) & (g-b<65) & (r>32) & (b>28))
    # The notice about the payment is wider than any receipt. Keep its dark
    # surface out, so the part of a receipt above or below it stands alone.
    margins = np.concatenate((g[:, 40:58], g[:, 722:740]), axis=1)
    notice = cv.dilate(np.uint8(np.median(margins, axis=1) < 110)[:, None], np.ones((5, 1), 'u1'))
    service &= notice == 0
    _, labels, bounds, _ = cv.connectedComponentsWithStats(service.astype('u1'))
    for label, (x, y, w, h, area) in enumerate(bounds[1:], 1):
        if area < 750 or w < 46 or h < 6 or h > 105 or abs(x+.5*w-390)>58:
            continue
        if 824 < i < 838 and y+160 > 620:
            # The second receipt rises as a translucent copy of its source.
            continue
        roi = strip[y:y+h, x:x+w]
        mask = labels[y:y+h,x:x+w]==label
        # Counterforms in 100 and closed letters are isolated components
        # of this same material. Include them without touching the ink.
        outline = np.zeros((h, w), 'u1')
        curves, _ = cv.findContours(mask.astype('u1'), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
        cv.drawContours(outline, curves, -1, 1, cv.FILLED)
        mask = (outline != 0) & service[y:y+h,x:x+w]
        tint = np.median(roi[::3,::3][mask[::3,::3]],axis=0)
        _glass(roi,tint,1.,mask)
        if tint[1]-tint[2] >= 11 and 6 <= h <= 91:
            # The same colour until the receipt leaves under the header or
            # the notice, which can hide all but its lower edge.
            lift = np.clip((y+160-178.)/30., 0., 1.)
            _paid_material(roi, mask, lift)
    return frame
