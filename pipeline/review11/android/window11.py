"""Keep the native gesture, clock and toolbar silhouettes over unobscured wallpaper."""
from functools import lru_cache
import numpy as np
import cv2 as cv
from layers import over, smooth, u8, wallpaper


def blue(frame, i):
    # Track the attachment by its fill just before it passes the composer
    # on either side of the pause. Work in the 780-wide Android RGB crop.
    if not 283 <= i <= 365:
        return
    search = frame[744:1020, 150:774].astype('f')
    r, g, b = search.transpose(2, 0, 1)
    hit = np.where(((g > r+14) & (g > b+25)).sum(1) > 156)[0]
    if not len(hit):
        return
    top = max(0, hit[0]-1)
    area = frame[top+744:1020, 150:774]
    r, g, b = search[top:].transpose(2, 0, 1)
    yy, xx = np.ogrid[:len(area), 150:774]
    opacity = smooth((g-r+2.)/18.)*smooth((g-b+1.)/21.)
    # Retain the competing colours in the TGS at the end of the caption.
    confetti = (xx > 438) & (xx < 491) & (yy >= 193) & (yy < 242)
    opacity *= np.where(confetti, smooth((g-b-36.)/15.)*smooth((g-r-18.)/10.), 1.)
    paper = np.float32([214., 236., 255.])
    blue = np.float32([52., 152., 220.])
    muted = np.float32([89., 131., 166.])
    # Map antialias coverage of the file name, byte count and checks to
    # their new accent independently from the dark caption lettering.
    def paint(accent, original):
        level = .299*r + .587*g + .114*b
        alpha = np.clip((239.5-level)/(239.5-original), 0., 1.)
        return paper + (accent-paper)*alpha[..., None]
    fill = area.astype('f') * (paper / np.float32([224., 255., 200.]))
    names = np.where((yy < 65)[..., None], paint(blue, 132.), paint(muted, 154.))
    fill = np.where(((yy < 113) & (xx >= 273))[..., None], names, fill)
    fill = np.where(((yy >= 190) & (xx > 608))[..., None], paint(muted, 113.), fill)
    # The icon consists of a blue disc, the live white progress arc and
    # the native file mark. Recover their separate alpha from the source.
    dist = np.hypot(xx-224.6, yy-62.8)
    ring = (dist < 54.) & (xx < 278)
    core = np.clip((r-120.) / 119., 0., 1.)
    glyph = blue + (np.float32([240., 249., 255.])-blue)*core[..., None]
    disc = np.where((dist < 40.)[..., None], glyph, paint(blue, 163.))
    fill = np.where(ring[..., None], disc, fill)
    over(area, fill, opacity)


@lru_cache(4)
def signs(edit, stamp):
    # Extract antialias coverage from the original AVD clock and symbols.
    source = edit.still(stamp)
    mask = np.zeros((108, 780), 'f')
    for left, right in ((39, 140), (644, 751)):
        region = np.s_[23:75, left:right]
        value = source[region].astype('f').min(2)
        background = cv.morphologyEx(value, cv.MORPH_OPEN,
                                     cv.getStructuringElement(cv.MORPH_ELLIPSE, (21, 21)))
        mask[region] = np.clip((value-background-5.)/np.maximum(1., 247.-background), 0., 1.)
    return mask


@lru_cache(3)
def header(key):
    # The app applies the chat fade to its message list, not its wallpaper.
    # Match that draw order with the same crop used by the emulator.
    field = wallpaper(key, 'Valentine' if key == 'pm_noforwards' else 'Math')[:200].copy()
    y, x = np.ogrid[:200, :780]
    y = y.astype('f') + .5
    x = x.astype('f') + .5
    dx = np.minimum(np.minimum(abs(x-56.4), abs(x-723.6)), np.maximum(abs(x-390.)-232.5, 0.))
    edge = np.hypot(y-155.35, dx)-44.8
    # The AVD's upper wallpaper treatment attenuates pattern contrast to
    # ~20% at the status row. Measure the remaining colour falloff on
    # unoccluded Math and Valentine exposures from the two chat pages.
    wash = cv.GaussianBlur(field, (0, 0), 5.0)
    field += (wash-field)*(.82*smooth((201.-y)/107.))[..., None]
    cast = [2., 0., 20.] if key == 'effects' else [-8., -15., 4.]
    field += np.float32(cast)*smooth((111.-y)/120.)[..., None]
    field *= 1.-.063*np.exp(-np.maximum(edge, 0.)/4.7)[..., None]
    # Mask out the buttons themselves and feather over the top 27dp.
    opacity = smooth((edge-.28)/1.4)*smooth((179.-y)/74.)
    return field, opacity


def clear(edit, frame, stamp, weight=1., shade=1.):
    if edit.key == 'translations' or weight == 0.:
        return frame
    field, alpha = header(edit.key)
    level = 1.
    if edit.key == 'pm_noforwards':
        # The menu dims the uncovered right margin together with the chat.
        level = float(np.clip(frame[12:84, 750:].mean() / field[12:84, 750:].mean(), .68, 1.))
        if level > .99:
            level = 1.
    glass = field*level
    mask = signs(edit, stamp)
    glass[:108] += (255. - glass[:108])*mask[..., None]
    over(frame[:200], glass, alpha*weight)
    return frame


@lru_cache(1)
def bell(edit):
    # Reuse the archive's stationary Android row. The native Search and
    # Added to Chats glass both contain ~15% of the page below. Restore
    # the transmitted wallpaper without changing any foreground shapes.
    from layers import diffuse
    paper = wallpaper('translations', 'Math')
    buttons = edit.still(0)[985:].astype('f')
    y, x = np.ogrid[985:1170, :780]
    x = x.astype('f')+.5
    y = y.astype('f')+.5
    dx = np.minimum(abs(x-56.8), np.maximum(0., abs(x-442.3)-280.8))
    d = np.hypot(y-1109.7, dx)-42.8
    shadow = 1.-.060*np.exp(-np.maximum(d, 0.)/5.4)
    clear = paper[985:]*shadow[..., None]
    white = smooth((x-3.)/39.)*smooth((690.-x)/68.)
    surface = smooth((buttons.min(2)-107.)/122.)*white
    buttons += (.153*surface)[..., None]*(diffuse(paper[962:], 19.)[23:]-255.)
    clean = clear+(buttons-clear)*np.clip(.36-d, 0., 1.)[..., None]
    return clean, y


# Horizontal positions of the Chinese chat's first opaque column in the
# incoming AVD slide. The departing positions use the corrected R9 travel.
ENTER = (758, 656, 542, 428, 343, 264, 205, 163, 136, 108, 77, 67, 58,
         50, 41, 33, 26, 20, 13, 9, 6, 4, 2, 2, 1)


@lru_cache(2)
def status_plate(edit, idx):
    # Remove only the stationary system glyphs, so an additional 10:30
    # never travels with a page. Keep the actual AVD rendering underneath.
    source = edit.still(idx)[:106].copy()
    mask = cv.dilate(np.uint8(signs(edit, idx)[:106] > .025), np.ones((5, 5), 'u1'))
    return cv.inpaint(source, mask, 4., cv.INPAINT_NS)


def channel(edit, i, frame):
    from r8glide import slides
    if i < 239 or i >= 529:
        edge = 780
    elif i <= 263:
        edge = ENTER[i-239]
    elif i <= 509:
        edge = 0
    else:
        edge = slides['translations'][2][i-509]
    if edge:
        surface, y = bell(edit)
        # At either resting position the fourth paragraph just touches
        # the bell. Clear the whole line before the button's top shadow.
        rest = max(smooth((15.-i)/8.), smooth((i-193.)/7.))
        # Fade the ink a little earlier than the page itself in the two
        # paragraphs that rest just under the toolbar. Keep the paper
        # carried to the actual top edge of the recorded controls.
        if rest:
            limit = min(edge, 655 if i < 197 or i > 500 else 644)
            if limit > 31:
                area = frame[985:1066, 31:limit]
                start = 1005. if 193 <= i < 500 else 990.
                ink = smooth((y[:len(area)]-start)/33.)*rest
                over(area, np.float32([254.,254.,254.]), ink)
        opacity = smooth((y-1013.)/52.)
        over(frame[985:, :edge], surface[:, :edge], opacity)
    # Normally keep the unmodified native status strip. During pane
    # transitions the interleaved page crops must share one set of glyphs.
    if 238 <= i <= 245 or 510 <= i <= 528:
        upper = np.hstack([status_plate(edit, 0)[:, :edge],
                           status_plate(edit, 267)[:, :780-edge]]).astype('f')
        upper += (255.-upper)*signs(edit, 0)[:106, :, None]
        if i <= 245:
            # As the notification moves up, the topmost 20dp go under
            # the Android clock. Its own native card still clears below.
            frame[:106] = u8(upper)
            incoming(edit, i, frame, edge)
        else:
            frame[:106] = u8(upper)


def composer(edit, i, frame):
    if not (282 <= i <= 291 or 355 <= i <= 377):
        return
    # The moving edge is measured before grading. Keep system and picker
    # UI untouched when the history moves behind the glass.
    if i <= 291:
        top = [984, 993, 997, 1004, 1007, 1010, 1014, 1015, 1018, 1020][i-282]
        fade = float(smooth((292.-i)/3.))
    elif i <= 367:
        top = 1020
        fade = float(smooth((i-354.)/3.))
    else:
        top = [1015, 1004, 990, 983, 982, 982, 975, 964, 951, 945][i-368]
        fade = float(smooth((378.-i)/4.))
    from upload import winter
    paper = winter(edit)[49:]
    y = np.arange(top-34, top, dtype='f')[:, None]
    yy, xx = np.ogrid[top-34:top, :780]
    amount = smooth((y-top+32.)/30.)*fade
    if i >= 363:
        # The paperclip moves independently above the input at the end.
        amount = amount*smooth((np.hypot(yy-top+51., xx-718.)-37.)/4.)
    over(frame[top-34:top], paper[top-34:top], amount)
    if 355 <= i < 362:
        # The recorded placeholder and microphone are still idle. Restore
        # this whole moving row before their animation starts on f362.
        frame[top:1107] = edit.still(300)[top+49:1156]
        # Let the placeholder clear before the first word reappears.
        placeholder = frame[1034:1091, 94:272]
        over(placeholder, np.float32([235., 244., 251.]), smooth((i-357.)/5.))
        return
    if i > 367:
        return
    # Tint only the pale glass. Keep all characters, the microphone and
    # the original send animation, including antialiased icon edges.
    end = 1047 if i == 282 else 1106
    view = frame[top:end]
    y, x = np.ogrid[top:end, :780]
    dx = np.maximum(np.abs(x-389.5)-333., 0.)
    dy = np.maximum(0., np.maximum(top+42.-y, y-1062.5))
    dist = np.hypot(dx, dy)-42.5
    value = view.astype('f')
    strength = smooth((value.min(2)-128.)/88.)*smooth((-dist-.1)/2.)
    if i == 282:
        strength *= smooth((1048.-y)/13.)
    if i >= 362:
        strength *= smooth((368.-i)/3.)
    tint = np.float32([235., 244., 251.]) + np.float32([2., -4., 2.])*(x/780.)[..., None]
    over(view, tint, strength*.93)


def incoming(edit, i, frame, edge):
    # The raw notification briefly exposes two sets of header labels.
    # Split the clean controls at the measured page boundary before
    # fading the native notification. Keep the clock on its own layer.
    from bars import windows
    from layers import diffuse
    for china, x, count in ((False, 0, edge), (True, edge, 780-edge)):
        if count:
            frame[104:284, x:x+count] = edit.still(267 if china else 191)[104:284, :count]
            field, weight = windows(china)
            over(frame[104:261, x:x+count], field[19:, :count], weight[19:, :count])
    t = i-237
    alpha = 1. - smooth((t-1.)/5.)
    if not alpha:
        return
    y0 = 107-round(155.*smooth(t/10.))
    top = max(66, y0)
    bottom = y0+182
    tile = frame[top:bottom]
    card = edit.still(236)[107:289].copy()
    y, x = np.ogrid[top:bottom, :780]
    dx = np.maximum(abs(x-389.5)-339., 0.)
    dy = np.maximum(abs(y-y0-90.)-47., 0.)
    distance = np.hypot(dx, dy) - 38.
    gain = smooth((y-66.)/40.)
    if t > 1:
        card = diffuse(card, 2.8*smooth((t-1.)/5.))
    # A near-opaque card occludes the title rather than exposing two
    # sets of type during the slide. The surface then retracts with it.
    cover = smooth((alpha-.01)/.21)
    under = np.float32([246., 248., 249.])
    over(tile, under, smooth((1.-distance)/2.)*cover*gain)
    over(tile, card[top-y0:], smooth((1.-distance)/2.)*smooth((alpha-.17)/.66)*gain)
