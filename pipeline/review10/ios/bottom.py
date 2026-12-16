#!/usr/bin/env python3
"""Rebuild the two bottom shots from the English 3× simulator takes.

Run .venv/bin/python pipeline/review10/ios/bottom.py from the repository.
The edit happens before touch rendering, downsampling and H.264 encoding.
"""
from pathlib import Path
from functools import lru_cache
import argparse
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R9 = ROOT / 'pipeline/review9/ios17'
WORK = ROOT / '.local/create10/ios'
DEST = ROOT / '.local/create10/final/iOS'
JOBS = json.loads((R9 / 'jobs.json').read_text())
SCENES = ('more_upload', 'no_ads')
W, H, FOOT = 1206, 1809, 60
MARGIN = 28 * 3


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('scenes', nargs='*')
    p.add_argument('--project', type=Path, default=ROOT / '.local/current')
    p.add_argument('--takes', type=Path, default=ROOT / '.local/review9/ios17')
    p.add_argument('--work', type=Path, default=WORK)
    p.add_argument('--out', type=Path, default=DEST)
    p.add_argument('--render', choices=SCENES, help=argparse.SUPPRESS)
    args = p.parse_args()
    names = args.scenes or SCENES
    if set(names) - set(SCENES):
        p.error('Expected more_upload or no_ads')
    work, dest, project, takes = (x.resolve() for x in (args.work, args.out, args.project, args.takes))
    work.mkdir(parents=True, exist_ok=True)
    dest.mkdir(parents=True, exist_ok=True)
    if not args.render:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        env['PATH'] = os.pathsep.join([str(project / 'pipeline/bin'), str(Path(sys.executable).parent), env['PATH']])
        # Review 9's crop and encoder are configured per process.
        for key in names:
            subprocess.run([sys.executable, __file__, '--render', key, '--project', project,
                            '--takes', takes, '--work', work, '--out', dest],
                           env=env, check=True)
        return
    key = args.render
    job = JOBS[key]
    sys.path.insert(0, str(R9))
    sys.argv = [str(R9 / 'render.py'), key, job['batch'], 'review10',
                '--project', str(project), '--takes-root', str(takes), '--output', str(work)]
    global cv, np, smooth, ramp, combine, tangent, engine
    from render import Cut, cv, np, smooth, engine, write, read, sha
    from travel import ramp, combine, tangent
    from replay import check

    class Bottom(Cut):
        def setup(self):
            super().setup()
            assert self.region == 'bottom' and self.n == job['frames']
            self.metadata.update(viewport='bottom', bottom_margin_pt=MARGIN / 3)
            # The history corrections expect the old 753-origin window.
            # Use it until composition, then retain the last safe-area strip.
            if self.key == 'more_upload':
                old_shift = self.timeline.shift
                self.timeline.shift = lambda *args: rigid_rows(self, old_shift, *args)
                taps = self.taps['taps']
                taps[0]['x'] = 48.     # centre of 40 pt attachment button
                taps[1]['x'] = 127.    # File tab
                taps[2]['x'] = 123.    # Presets.zip
            for t in self.taps['taps']:
                t['y'] -= FOOT / 3.
            self.metadata['touches'] = [dict(t, frame=round(t['t'] * 60)) for t in self.taps['taps']]

        def hook(self, src, geo, i, pixels):
            self.src, self.crop = src, geo.crop
            assert self.crop == (0, 753, W, H)
            if i == 0:
                self.paper = self.timeline.paper(pixels)
                # Recover the real wallpaper below the old crop. Use the
                # transfer already measured by History on this very take.
                stem = 'Gaming' if self.key == 'no_ads' else 'Winter'
                bg = cv.imread(str(project / 'pipeline/clips' / self.key / 'assets/bg4' / (stem + '.png')))
                bg = cv.resize(bg, (1210, 2622))[641:, 2:1208, ::-1]
                samples = bg[112:-FOOT:4, ::4].reshape(-1, 3)
                observed = self.paper[::4, ::4].reshape(-1, 3)
                fit = np.linalg.lstsq(np.column_stack((samples, np.ones(len(samples)))), observed, rcond=None)[0]
                self.canvas = cv.transform(bg, fit.T.astype('f'))
                if self.key == 'more_upload':
                    self.tail = engine.VideoSource.frames(src, (0, 2562, W, FOOT), 122, 170)
                else:
                    self.upper = engine.VideoSource.frames(src, (0, 641, W, 112), 0, self.n)
            # The Review 9 source contains the media cadence repair, the
            # HUD zoom, native gallery slide, file lift and closing animation.
            img = self.image(i, pixels)
            if self.key == 'more_upload':
                return upload(self, i, img)
            return channel(self, i, img)

        def publish(self):
            import shutil
            target = dest / (self.key + '.mp4')
            shutil.copyfile(self.root / target.name, target.with_suffix('.building'))
            target.with_suffix('.building').replace(target)
            path = work / 'taps.json'
            doc = read(path) if path.exists() else {}
            doc['iOS/' + target.name] = dict(sha256=sha(target), taps=[
                dict(frame=t['frame'], x=round(t['x'] * 780 / 402),
                     y=round((t['y'] - 251) * 780 / 402), kind=t['kind'])
                for t in self.metadata['touches']
            ])
            write(path, doc)

    for path, expected in job['inputs'].items():
        check(takes / path, expected)
    Bottom(key, job['batch'], 'review10').finish()


@lru_cache(1)
def control_plate(edit):
    # Mute & Search come from the actual empty end of the history.
    # Their material is stable here, without a second row in the lens.
    src = edit.still(218)[1640:]
    # The short, centred native Mute control leaves an empty left slot.
    # Extend only the blank glass beside its label to span the bottom row.
    # Both rounded caps, SF glyphs and the magnifier remain at 3× scale.
    y, x = np.ogrid[1640:H + FOOT, :W]
    points = [0, 170, 446, 622, 894, 990, 996, W - 1]
    samples = [269, 439, 514, 690, 760, 856, 1056, W + 59]
    sx = np.interp(x, points, samples).astype('f')
    ref = cv.remap(src, np.broadcast_to(sx, src.shape[:2]),
                   np.broadcast_to((y[:len(src)] - 1640).astype('f'), src.shape[:2]),
                   cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    mute = np.hypot(np.maximum(np.abs(x - 533.5) - 390., 0.), y - 1724.5)
    search = np.hypot(x - 1061.5, y - 1724.5)
    d = np.minimum(mute, search)
    alpha = ramp((62.5 - d) / 2.)
    ambient = 1. - .065 * np.exp(-np.square(np.maximum(d - 60., 0.) / 15.))
    return ref, alpha[:len(ref)], ambient.astype('f')[..., None]


def channel(edit, i, frame):
    # Let the initial poll and movie occupy the shot. Do not leave a lone
    # clipped line of the next caption immediately above Mute. The small
    # change of framing follows the same scroll as the history.
    upper = next(edit.upper)
    shift = 106. * (1. - smooth((i - 43) / 35.) + smooth((i - 239) / 28.))
    y = np.arange(H + FOOT, dtype='f')[:, None]
    if shift > .001:
        # Move the poll and video together, leaving the previous duck and
        # the wallpaper on their own native path. Reuse the captured pixels
        # above the old viewport while the poll exits at speed.
        pos, delta = edit.timeline.offsets.get(i, (0., 0.))
        poll = 92. + (1582. if i > 223 else 0.) - pos + delta
        if i >= 275:
            poll = 92.
        front = np.vstack((upper, frame))
        dist = cv.absdiff(front, edit.canvas[:-FOOT])
        raw = cv.cvtColor(dist, cv.COLOR_RGB2GRAY)
        matte = cv.morphologyEx((raw > 15).astype('u1'), cv.MORPH_CLOSE, np.ones((7, 7), 'u1'))
        contours, _ = cv.findContours(matte, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
        cv.drawContours(matte, contours, -1, 1, cv.FILLED)
        matte = cv.GaussianBlur(cv.dilate(matte, np.ones((3, 3), 'u1')).astype('f'), (7, 7), 1.)
        origin = min(H, max(0, round(poll - 8)))
        # The sticker's native forward button may end 7 px above the poll.
        matte[:max(0, round(112 + poll - 5))] = 0.
        mat = np.float32([[1., 0., 0.], [0., 1., shift - 112.]])
        layer = cv.warpAffine(front, mat, (W, H), flags=cv.INTER_CUBIC)
        alpha = cv.warpAffine(matte, mat, (W, H), flags=cv.INTER_LINEAR)
        if origin < H:
            frame[origin:] = combine(layer[origin:], edit.paper[origin:], alpha[origin:])
        # The previous sender's share button is just 16 px inside the old
        # upper crop. Take it out of view with the last part of that scroll.
        if origin > 0:
            fade = smooth((126. - poll) / 33.)
            frame[:origin] = cv.addWeighted(frame[:origin], 1.-fade,
                                            edit.paper[:origin], fade, 0.)
    # Keep the entire advertising card, including its native lower corners.
    # Stop just before the following row during the pause on the close icon.
    pause = smooth((i - 91) / 12.) * smooth((134 - i) / 11.)
    end = 1637. - 23. * pause - 3. * smooth(shift / 106.)
    reach = 98. - 84. * pause - 37. * smooth(shift / 106.)
    clear = ramp((y - end + reach) / reach)
    clear *= 1. - smooth((i - 140) / 7.) * smooth((238 - i) / 8.)
    clear = np.maximum(clear, ramp((y - 1608.) / 46.))
    out = np.vstack((frame, edit.canvas[-FOOT:]))
    # While the first card rests, carry the movie right up to its lower
    # corners. Release the clipping mask as its own caption scrolls in.
    rest = 1. - smooth((i - 37) / 9.) + smooth((i - 265) / 8.)
    if rest > 0.:
        yy, xx = np.ogrid[1500:1640, :W]
        d = np.hypot(np.maximum(np.abs(xx - 524.5) - 451.7, 0.), np.maximum(yy - 1587., 0.))
        border = ramp((d - 42.) / 2.)
        inner = ramp((d - 39.2) / 2.) * ramp((yy - 1586.) / 11.)
        region = frame[1500:1640]
        clipped = combine(np.full_like(region, 251), region, inner)
        clipped = combine(edit.paper[1500:1640], clipped, border)
        region[:] = combine(clipped, region, rest)
        clear[1500:1640] *= 1. - rest
    out[1500:H] = combine(edit.paper[1500:], frame[1500:], clear[1500:H])
    # After the ad is dismissed the forward control moves down by
    # almost one screen. Land above the toolbar and ease the extra
    # clearance out during the next flick. The wallpaper remains fixed.
    if 124<=i<258:
        amount=smooth((i-123)/18.)*smooth((258-i)/20.)
        dy=61.*amount
        plane=frame if 130<=i<=257 else out[:H]
        visible=plane.copy()
        if 130<=i<=243:
            # The native blur overlaps the last few pixels of the share
            # circle. Carry the material from its upper rim down to the lower edge.
            pos,delta=edit.timeline.offsets.get(i,(0.,0.))
            cy=1615.-(pos-delta if i>=223 else 0.)
            cx=696.
            yy,xx=np.ogrid[1472:1670,:W]
            radius=np.hypot(xx-cx,yy-cy)
            # The system surface starts at y=1665. Keep the rounded
            # edge of the floating control as the ad clears it.
            curve=smooth((i-130.)/15.)*smooth((237.-i)/4.)
            rim=ramp((46.-radius)/2.)*ramp((yy-1600.)/30.)
            contact=visible[1472:1670]
            tint=np.broadcast_to(np.median(edit.still(218)[1582:1592,687:705],axis=(0,1)).astype("u1"),contact.shape)
            material=combine(tint,edit.paper[1472:1670],rim)
            restore=ramp((yy-1628.)/13.)*ramp((xx-634.)/12.)*ramp((761.-xx)/12.)*curve
            contact[:]=combine(material,contact,restore)
        if 130<=i<=257:
            yy,xx=np.ogrid[1580:H,:W]
            feather=8.+62.*smooth((i-211.)/18.)
            fall=ramp((yy-1664.+feather)/feather)
            # Only the sticker, ad and its own forward affordance lie here.
            active=smooth((i-130.)/8.)*smooth((238.-i)/3.)
            yi=1615.
            if i>=223:
                pos,delta=edit.timeline.offsets.get(i,(0.,0.))
                yi-=pos-delta
            gap=ramp((np.hypot(xx-696.,yy-yi)-44.)/5.)
            opacity=np.maximum(fall*(1.-active+active*gap),ramp((yy-1658.)/6.))
            # The next poll enters the crop while the list is still moving.
            # Keep its leading edge monotone at the bottom of the viewport.
            if i>=245:
                opacity=opacity+(clear[1580:H]-opacity)*smooth((i-245)/11.)
            visible[1580:]=combine(edit.paper[1580:],visible[1580:],opacity)
        else:
            visible[1604:]=out[1604:H]
        # Move only actual cells relative to the fixed capture background.
        src=visible[:1665]
        wall=edit.paper[:1665]
        d=cv.absdiff(src,wall).max(2)
        a=cv.morphologyEx(np.uint8(d>18),cv.MORPH_CLOSE,np.ones((5,5),'u1'))
        contours,_=cv.findContours(a,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
        cv.drawContours(a,contours,-1,1,cv.FILLED)
        a=cv.GaussianBlur(cv.dilate(a,np.ones((3,3),'u1')).astype('f'),(5,5),.95)
        transform=np.float32([[1.,0.,0.],[0.,1.,-dy]])
        panel=cv.warpAffine(src,transform,(W,1665),flags=cv.INTER_CUBIC)
        mask=cv.warpAffine(a,transform,(W,1665))
        fresh=combine(panel,wall,mask)
        out[:1665]=combine(fresh,out[:1665],ramp(amount*12.))
    ref, alpha, shade = control_plate(edit)
    out[1640:] = np.rint(out[1640:] * shade).astype('u1')
    out[1640:H] = combine(ref, out[1640:H], alpha)
    return out[FOOT:].copy()


# Captured edge positions in 3× screen pixels. In particular, the old
# microphone moves beyond the capture as the Send button takes over.
RIGHT = [1045, 1052, 1063, 1077, 1091, 1105, 1123, 1138, 1150,
         1159, 1165, 1168, 1171, 1173, 1175, 1177, 1178, 1179, 1180]
TOP = [1665, 1654, 1641, 1625, 1611, 1602, 1591, 1574, 1558, 1547]
LIP = {123: 1782., 124: 1647., 285: 1687., 286: 1739., 287: 1777.,
       288: 1853.}


@lru_cache(1)
def tab_map():
    # 65 px side inset in the native sheet. Reclaim 38 px between tabs
    # and retain the original widths of all six glyphs and labels.
    x = np.arange(W, dtype='f')
    offset = np.full_like(x, -19.)
    for n, start in enumerate([271., 451., 638., 828., 1019.]):
        offset += (7. if n < 2 else 8.) * ramp((x - start) / 31.)
    return x + offset


def tabs(i, f):
    # Vertical position of the native 186 px lens, measured on the Poll
    # glyph. Delay the vertical adjustment until the whole bar is in view.
    enter = (1845, 1824, 1799, 1780, 1753, 1735, 1722, 1704, 1692, 1681,
             1668, 1659, 1652, 1646, 1638, 1633, 1629, 1626, 1622, 1621, 1619, 1618)
    leave = (1625, 1631, 1643, 1656, 1670, 1678, 1692, 1706, 1723, 1740, 1756,
             1770, 1784, 1804, 1824, 1843, 1860)
    lip = enter[i - 124] if i < 146 else leave[i - 271] if i > 270 else 1617
    shift = 18. * smooth((1683 - lip) / 49.)
    y, x = np.ogrid[1480:H + FOOT, :W]
    y, x = y.astype('f'), x.astype('f')
    # Move only the lens. Do not distort the circles in the gallery,
    # the file rows or the corners of the host sheet. At the trailing edge
    # the last exposed material below the bar is available in the take.
    src = f[1480:]
    ly = y - (lip + 92.5)
    lx = x - np.clip(x, 157.5, W - 158.5)
    old = np.hypot(lx, ly)
    now = np.hypot(tab_map() - np.clip(tab_map(), 157.5, W - 158.5), ly + shift)
    sx = np.broadcast_to(tab_map(), now.shape)
    sy = np.broadcast_to(y - 1480. + shift, now.shape)
    bar = cv.remap(src, sx, sy, cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    k = np.maximum(0., 100. / np.maximum(old, 1.) - 1.)
    outside = cv.remap(src, x + lx * k, y - 1480. + ly * k, cv.INTER_LINEAR,
                       borderMode=cv.BORDER_REPLICATE)
    base = combine(outside, src, ramp((99. - old) / 4.))
    # Stop just outside the real highlight. On Files, pulling pixels
    # above this tangent also pulls in 2 px of the next row's black type.
    lip_alpha = ramp((96. - now) / 3.)
    if 190 <= i <= 271:
        clean = ramp((x - 195.) / 36.) * ramp((877. - x) / 36.) * ramp((-ly - 98.) / 8.)
        lip_alpha *= 1. - clean * ramp((now - 92.) / 1.5)
    src[:] = combine(bar, base, lip_alpha)


def field_top(i):
    if 366 <= i <= 375:
        return TOP[i - 366]
    return 1545 if i < 125 or i >= 376 else 1665


def rigid_rows(edit, old_shift, i, frame, window, pos, dy):
    """Keep the history rigid down to the edge of the input during return."""
    out = old_shift(i, frame, window, pos, dy)
    if not 358 <= i <= 378:
        return out
    top = field_top(i)
    y, x = np.ogrid[1040:top, :W]
    y, x = y.astype('f'), x.astype('f')
    scale = edit.timeline.offsets
    def sample(img, amount):
        grid = np.broadcast_to((y - amount), (len(y), W))
        xx = np.broadcast_to(x, grid.shape)
        source = cv.remap(img, xx, grid, cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
        ref = cv.remap(edit.paper, xx, grid, cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
        dist = cv.cvtColor(cv.absdiff(source, ref), cv.COLOR_RGB2GRAY)
        matte = cv.morphologyEx((dist > 14).astype('u1'), cv.MORPH_CLOSE, np.ones((9, 9), 'u1'))
        contours, _ = cv.findContours(matte, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
        cv.drawContours(matte, contours, -1, 1, cv.FILLED)
        alpha = cv.GaussianBlur(matte.astype('f'), (5, 5), .8)
        return combine(source, edit.paper[1040:top], alpha)
    strip = sample(frame, dy)
    if dy < -5.:
        # Recover newly exposed rows from their nearest unobstructed
        # exposure. The keyboard and its text remain on their original clock.
        for j in reversed(sorted(window)):
            if j >= i:
                continue
            offset = scale.get(j, (0., 0.))[0] - (pos - dy)
            if offset >= 3.:
                strip = combine(sample(window[j], offset), strip, ramp((y - top - dy + 86.) / 42.))
                break
    out[1040:top] = combine(strip, out[1040:top], ramp((y - 1040.) / 80.))
    return out


def field(frame, i, y, x):
    # Preserve every SF glyph at the original scale. Only remove width in
    # the empty horizontal gaps *after* the text on each line. The last
    # line also has space for the smile and Send button.
    left, right = np.roll(frame, FOOT, axis=1), np.roll(frame, -FOOT, axis=1)
    upper = ramp((x - 962.) / 35.)
    lower = ramp((x - 857.) / 26.)
    above = ramp((1694. - y) / 5.)
    if 285 <= i <= 369:
        above = 0.
    if 360 <= i <= 372:
        # At the return, the first line rises in one motion as the field
        # grows. Reveal its trailing letters above the smile, not through it.
        a = ramp((x - 793.) / 88.) * (1. - above * smooth((i - 369.) / 3.))
        glass = np.broadcast_to(frame[:, 922:923], frame.shape)
        left = combine(glass, left, a * ramp((y - field_top(i) - 25.) / 10.))
    mat = lower + (upper - lower) * above
    return combine(right, left, mat)


def composer(edit, i, f):
    # Keep the active layer separate from both the moving history and the
    # sheet. The discarded 8 pt gutters included a piece of the next avatar.
    y, x = np.ogrid[1480:H + FOOT, :W]
    margin = f[1480:]
    paper = edit.canvas[112 + 1480:]
    source = margin
    if i in LIP:
        source = np.vstack((edit.still(122 if i < 125 else 300)[1480:], paper[-FOOT:]))
    r = 60. + {120: 6., 121: 6., 122: 9., 123: 12., 124: 14.}.get(i, 0.)
    clip = np.hypot(x - 143.5, y - 1724.5) - r
    top = field_top(i)
    edge = 1182 if i < 125 or i >= 375 else 1045
    if 358 <= i < 375:
        edge = RIGHT[i - 358]
    # Continuous native corners on a multi-line input. Use a generous matte
    # around the glass, retaining the real highlight, outline and thin shadow.
    tx = np.maximum(0., np.maximum(220. + 60. - x, x - (edge - 120.)))
    ty = np.maximum(0., np.maximum(top + 60. - y, y - 1725.))
    field_edge = np.power(tx**2.6 + ty**2.6, 1./2.6) - 60.
    mask = np.minimum(clip, field_edge)
    typed = field(source, i, y, x)
    if 284 <= i <= 358:
        mic = np.hypot(x - 1061.5, y - 1724.5) - 60.
        mask = np.minimum(mask, mic)
    # Clear only the area covered by the original composer. Keep the movie,
    # the reaction, and the active history at the top of the strip intact.
    motion = smooth((i - 358) / 4.) * smooth((384 - i) / 5.)
    reach = 12. + 56. * motion
    bg = combine(paper, margin, ramp((y - top + reach) / (reach - 1.)))
    if i < 125 or i >= 376:
        # The visible avatar's lower tangent is above the bottom of its row.
        bg = combine(paper, bg, ramp((141. - x) / 25.) * ramp((y - 1502.) / 26.))
    shadow = 1. - .035 * np.exp(-np.square(np.maximum(0., mask) / 13.))
    bg = np.rint(bg * shadow[..., None]).astype('u1')
    result = combine(typed, bg, ramp((6. - mask) / 4.) * ramp((y - top + 2.) / 2.))
    if 358 < i <= 365:
        # The original mic runs into the right screen edge mid-transition.
        # Recede it into the widening input, with a complete native outline.
        phase = smooth((i - 358) / 7.)
        zoom = 1. - .72 * phase
        mx = 1061.5 + 32. * phase
        dx = (x.astype('f') - mx) / zoom + 1121.5
        dy = (y.astype('f') - 1724.5) / zoom + 1724.5
        mic = cv.remap(edit.still(357), np.broadcast_to(dx, mask.shape),
                       np.broadcast_to(dy, mask.shape), cv.INTER_CUBIC)
        alpha = ramp((63. - np.hypot(dx - 1121.5, dy - 1724.5)) / 2.5)
        result = combine(mic, result, alpha * (1. - phase))
    if i in LIP:
        cover = ramp((tangent(y, x, LIP[i], 132.) + 2.) / 4.)
        result = combine(margin, result, cover)
    margin[:] = result


def faces(edit, i, frame):
    # On the rapid return the client pins each avatar to the field until
    # its successor overtakes it. Keep those circles on their own track so
    # the two history samples cannot produce a double exposure.
    pos, dy = edit.timeline.offsets[i]
    travel = dy - pos
    stop = field_top(i) - 79.
    alicia = travel - 102.
    second = max(alicia + 171., min(stop, 250. + travel))
    third = max(second + 158., min(stop, 1121. + travel))
    frame[:field_top(i), :128] = edit.paper[:field_top(i), :128]
    for center, shot, row in [(alicia, 0, 1452), (second, 300, 250), (third, 300, 1121)]:
        y0, y1 = max(0, int(center) - 58), min(field_top(i), int(center) + 59)
        if y1 <= y0:
            continue
        mat = np.float32([[1., 0., 0.], [0., 1., center - row - y0]])
        plate = cv.warpAffine(edit.still(shot), mat, (128, y1 - y0), flags=cv.INTER_CUBIC)
        y, x = np.ogrid[y0:y1, :128]
        alpha = ramp((53. - np.hypot(y - center, x - 71.5)) / 2.)
        zone = frame[y0:y1, :128]
        zone[:] = combine(plate, zone, alpha)


def filing(edit, i, frame):
    # Keep the whole native animated sticker visible when lowering the
    # viewport. Anchor the cabinet to the top left of the video bubble.
    if 271 <= i < 369:
        return
    offset = 0.
    if i >= 369:
        pos, dy = edit.timeline.offsets[i]
        offset = 1554. + pos - dy
    scale = .848
    end = min(H, round(595. - offset))
    if end <= 1:
        return
    source = frame[:end, 116:840]
    paper = edit.paper[:end, 116:840]
    if 124 <= i <= 270:
        tint = np.median(frame[60:78, 858:1060].astype('f') /
                         np.maximum(edit.paper[60:78, 858:1060].astype('f'), 1.))
        tint = np.clip(tint, .6, 1.)
        paper = cv.convertScaleAbs(paper, alpha=tint)
    if 130 <= i <= 270:
        # As the sheet passes over the sticker only use its uncovered area.
        # The full right edge of the screen is in the dimmed wallpaper.
        lip = np.flatnonzero(np.min(frame[:700, 778], axis=1) > 220.)
        cut = int(lip[0]) if len(lip) else end
    else:
        cut = end
    cut = min(end, cut)
    if cut <= 1:
        return
    # While travelling through the top edge the original is partly
    # outside the retained window. Recover the cabinet's fixed upper edge
    # from the next fully visible exposure in the same 3× recording.
    pad = 50 if 374 <= i <= 383 else 0
    layer, ref = source, paper
    if pad:
        recover = np.float32([[1., 0., 0.], [0., 1., pad - offset]])
        size = (source.shape[1], pad)
        extension = cv.warpAffine(edit.still(389)[:, 116:840], recover, size, flags=cv.INTER_CUBIC)
        clear = cv.warpAffine(edit.paper[:, 116:840], recover, size, flags=cv.INTER_CUBIC)
        layer = np.vstack((extension, source))
        ref = np.vstack((clear, paper))
    mat = np.float32([[scale, 0., 28.*(1. - scale)], [0., scale, end*(1. - scale) - scale*pad]])
    matte = cv.cvtColor(cv.absdiff(layer, ref), cv.COLOR_RGB2GRAY)
    region = cv.morphologyEx((matte > 19).astype('u1'), cv.MORPH_CLOSE, np.ones((9, 9), 'u1'))
    outlines, _ = cv.findContours(region, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cv.drawContours(region, outlines, -1, 1, cv.FILLED)
    alpha = cv.GaussianBlur(cv.dilate(region, np.ones((3, 3), 'u1')).astype('f'), (7, 7), .85)
    shape = (source.shape[1], cut)
    small = cv.warpAffine(layer, mat, shape, flags=cv.INTER_CUBIC)
    m = cv.warpAffine(alpha, mat, shape, flags=cv.INTER_LINEAR)
    source[:cut] = combine(small, paper[:cut], m)


def upload(edit, i, frame):
    tail = next(edit.tail) if 122 <= i <= 291 else edit.canvas[-FOOT:]
    out = np.vstack((frame, tail))
    if 357 <= i <= 389:
        faces(edit, i, out)
    filing(edit, i, out)
    if 270 <= i <= 275:
        # Preserve the rounded table corner under the temporary selection
        # overlay. Copy only the neutral surface outside the moving file.
        top = [1006, 1022, 1041, 1122, 1275, 1501][i - 270]
        reference = edit.still(220)[1006:1086, 1080:1170][:, ::-1].copy()
        corner = out[top:top + 80, 36:126]
        corner[:] = combine(reference, corner, ramp((251. - reference[..., 1]) / 4.))
    if i == 270:
        # The next exposure advances the sheet by 16 pixels. Ease into
        # that travel on contact, keeping the header on its original path.
        y, x = np.ogrid[805:1590, :W]
        dy = 3. * ramp((y - 805.) / 42.) * ramp((1590. - y) / 36.)
        grid = np.broadcast_to((y - dy).astype('f'), (len(y), W))
        out[805:1590] = cv.remap(out, np.broadcast_to(x.astype('f'), grid.shape), grid, cv.INTER_CUBIC)
    if i < 125 or i >= 285:
        composer(edit, i, out)
    if 124 <= i <= 287:
        tabs(i, out)
    return out[FOOT:].copy()


if __name__ == '__main__':
    main()
