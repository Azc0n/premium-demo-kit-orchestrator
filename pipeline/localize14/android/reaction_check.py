"""Check the two Android reaction picker scrolls on delivered MP4s.

Indices are zero-based. Measure each frame against the grid itself. English
also had a horizontal slice through the frogs, so a pixel comparison with
the English MP4 alone cannot catch this regression.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from continuity import timeline
from scene_spec import DIRS, frames


SCENE = 'infinite_reactions'
SCROLLS = ((145, 328), (651, 709))
OPEN = (123, 144)
RECENT = (611, 651)
LIFT = (710, 828)
DUCK = (335, 385)
ENTRIES = ((35, 153), (495, 651))
PLACED = (913, 959)
CLOSING = (783, 808)
# Content coordinates relative to the first line of Rabbit Emoji. Keep
# the search field out of the grid, because its text and size can vary.
# Each pack has its own row centers and characteristic ink colors.
ROWS = {
    'recent': ((-189,), (125, 80, 8, 0, 4)),
    'hand': ((-61,), (70, 57, 0, 0, 3)),
    'rabbit': ((66, 136), (140, 4, 97, 0, 15)),
    'frog': ((267, 337), (140, 7, 24, 66, 24)),
    'duck': ((466, 536, 606, 676, 746), (134, 90, 6, 0, 22)),
    'robot': ((875, 945), (157, 1, 6, 1, 101)),
    'mad': ((1075, 1145, 1215), (107, 51, 4, 0, 18)),
}
# Title top, expected span in px, and lower bound on dark pixels.
TITLES = {
    'hand': (-129, 135, 630), 'rabbit': (0, 149, 680),
    'frog': (199, 175, 755), 'duck': (398, 132, 590),
    'robot': (808, 131, 592), 'mad': (1007, 124, 585),
}


def grid():
    # Columns correspond to all ink, yellow, red, green, dark. Avoid
    # template matching a particular TGS pose or individual video frame.
    guide = np.zeros((1800, 5), 'f')
    for centers, colors in ROWS.values():
        for y in centers:
            guide[500+y-24:500+y+24] = colors
    for top, _, _ in TITLES.values():
        guide[500+top:500+top+14, 0] = 32
    return cv.GaussianBlur(guide, (1, 15), 4.)


GUIDE = grid()


def hand_saturation(frame, top=404, bottom=487):
    # The opening Hand Emoji row contains four yellow gestures. A single
    # late-loading TGS can remain faint while the row as a whole is solid.
    # Inspect the most saturated pixels inside each cell independently,
    # ignoring changes in silhouette and the pastel paper underneath.
    saturation = cv.cvtColor(frame[top:bottom, 49:329], cv.COLOR_BGR2HSV)[:, :, 1]
    return [float(np.partition(tile.ravel(), -500)[-500:].mean())
            for tile in np.hsplit(saturation, 4)]


def picker(frame, previous, index_in_video):
    # Exclude the pack tabs and bottom corners. Infer the whole scroll
    # offset from the independently moving rows in this frame.
    b, g, r = cv.split(frame[190:640, 60:600:2])
    profile = np.array([
        ((b < 165) | (g < 165) | (r < 170)).sum(1),
        ((r > 172) & (g > 100) & (b < 102)).sum(1),
        ((g < 74) & (r > 90) & (b > 22)).sum(1),
        ((g > 153) & (r < 145) & (b < 180)).sum(1),
        ((r < 120) & (b < 120) & (g < 120)).sum(1),
    ], 'f').T
    scores = cv.matchTemplate(GUIDE, profile, cv.TM_CCOEFF_NORMED).ravel()
    # A large jump could lock onto the next pack. Limit search by the
    # preceding offset and the maximum travel on a native scroll tick.
    low, high = (470, 545) if previous is None else (previous-88, previous+36)
    start, stop = max(0, 690-high), min(len(scores), 690-low)
    if start >= stop:
        raise ValueError('Picker moved outside grid')
    index = start + int(scores[start:stop].argmax())
    offset, confidence = 690-index, float(scores[index])
    bad = []
    if confidence < .70:
        bad.append('alignment')

    # A cut through an emoji row erases pixels across all eight columns
    # together. Normal gaps between rows fall outside the inner 30 pixels.
    for name, (centers, _) in ROWS.items():
        for row, center in enumerate(centers):
            y = center + offset
            if not 205 <= y <= 622:
                continue
            band = profile[y-205:y-175, 0]
            if np.convolve(band, np.ones(4)/4, 'valid').min() < 23:
                bad.append(f'{name}/{row+1}@{y}')

    # A gap between packs must not carry the moving window's bottom
    # outline with it. Work in the actual measured content coordinates.
    lo,hi=max(196,offset+169),min(632,offset+189)
    if hi>lo:
        paper=frame[lo:hi,55:605].min(2)
        if ((paper<202).mean(1)>.90).any():
            bad.append('picker outline between packs')

    # Merely finding dark pixels is insufficient. A partial title such
    # as "Hand" instead of "Hand Emoji" is narrower than the real glyphs.
    for name, (top, width, ink) in TITLES.items():
        y = top + offset
        if not 196 <= y <= 616:
            continue
        mask = frame[y-5:y+20, 220:442].min(2) < 168
        if mask.sum()<ink:
            # The title settles a few pixels before its animated pack
            # icons. Locate the full glyph band, including near the tab row,
            # independently while preserving both ink and span thresholds.
            search=frame[y-16:y+24,220:442].min(2)<168
            rows=np.flatnonzero(search.sum(1)>6)
            # Ascenders and descenders can have only a few dark
            # pixels per scan line. Join adjacent glyph bands but
            # count only real source pixels in the resulting span.
            runs=np.split(rows,np.flatnonzero(np.diff(rows)>4)+1)
            lines=[run for run in runs if len(run) and 18<=run[-1]-run[0]+1<=26]
            if len(lines)==1:
                line=lines[0]
                mask=search[line[0]:line[-1]+1]
        cols = np.flatnonzero(mask.sum(0) > 1)
        if not cols.size or cols[-1]-cols[0] < width*.85 or mask.sum() < ink:
            bad.append(f'{name}/title@{y}')

    # Seven pack icons, independent of scroll. Omit the grey clock. During
    # the second entrance the native tab row itself unfolds as a group.
    # Keep checking the panel's rows and titles throughout that entrance.
    if index_in_video < 651 or index_in_video >= 659:
        tabs = frame[125:169, 55:605].min(2) < 130
        ink = [int(tile.sum()) for tile in np.array_split(tabs, 8, axis=1)[1:]]
        # The seven native icons scale together over four entrance frames.
        # Require all seven even during expansion and normalize by the
        # median area of the row. Keep the full-size limit at rest.
        limit = 240
        if 145 <= index_in_video <= 148:
            minimum = (30, 65, 96, 154)[index_in_video-145]
            limit = min(240, max(minimum, .37*float(np.median(ink))))
        if min(ink) < limit:
            bad.append('tabs')
    return offset, confidence, bad


def fade(frame):
    # The Mad Emoji rows disappear over message text of variable height.
    # The yellow area is a more stable landmark than whole-image MAE.
    b, g, r = cv.split(frame[173:599:2, 63:578:2].astype(np.int16))
    return int(((r-b > 100) & (r > 192) & (g > 94)).sum())


def recent_columns(frame):
    """Count separated silhouettes in the visible row, after camera registration."""
    b, g, r = cv.split(frame[196:418, 165:336])
    red = (r > 160) & (g < 109) & (b < 116)
    boxes = cv.connectedComponentsWithStats(np.uint8(red))[2][1:]
    hearts = [(int(n), 196+int(y+h//2)) for x, y, w, h, n in boxes if h > 25]
    if not hearts:
        return []
    _, y = max(hearts)
    b, _, r = cv.split(frame[y-31:y+31, 36:613].astype('i2'))
    warm = (r-b > 50) & (r > 144)
    columns = np.flatnonzero(warm.sum(0) > 5)
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > 1)+1)
    return [int((z[0]+z[-1])//2)+36 for z in runs if len(z) > 11]


def chosen(frame, i):
    """Track the opaque dark display and illuminated eyes independently."""
    x,y=(540,298) if i<734 else ((440,145) if i<790 else (295,170))
    roi=frame[y:(396 if i<790 else 780),x:704]
    b,g,r=cv.split(roi.astype('i2'))
    navy=(b>g+4)&(b>r+5)&(g<108)&(r<144)&(b<162)
    eyes=(g>155)&(b>165)&(r<105)
    boxes=cv.connectedComponentsWithStats(np.uint8(navy))[2][1:]
    return max(((int(n),x+int(u+w/2),y+int(v+h/2))
                for u,v,w,h,n in boxes
                if .73*h<w<1.56*h and h>=18 and n>=.25*w*h
                and eyes[v:v+h,u:u+w].sum()>.029*n),default=(0,0,0))


def duck_flight(frame, i):
    # Follow the short arc independently of the time taken by the native
    # reaction decoder. The selected duck must be bright over the dimmer,
    # on the way across the text and on its final blue seat.
    t = min(1., max(0., (i-336)/16.))
    u = t*t*(3.-2.*t)
    x = round(294.-128.*u-20.*np.sin(np.pi*u))
    y = round(278.+250.*u)
    b,g,r = cv.split(frame[y-28:y+28, x-28:x+28].astype('i2'))
    yy,xx = np.where((r>188) & (r-b>102) & (g>100))
    return len(xx), (abs(float(xx.mean())-28.) if len(xx) else 28.), (
        abs(float(yy.mean())-28.) if len(yy) else 28.)


def avatar_repetition(image):
    # A fixed avatar at the end of the viewport can be cut into two
    # copies at a horizontal splice. Search for repeated textured bands
    # without assuming a face, a hat colour, or the heights of the messages.
    stripe=image[785:,24:80,1].astype('f')
    mask=cv.boxFilter(stripe,cv.CV_32F,(56,16))[:,28]
    var=cv.boxFilter(stripe**2,cv.CV_32F,(56,16))[:,28]-mask**2
    peak=0.
    for shift in range(17,110):
        v=var[:-shift]*var[shift:]
        ix=np.flatnonzero((v>900**2) & (var[:-shift]>600)&(var[shift:]>600))
        ix=ix[(ix>=8)&(ix<len(v)-8)]
        if not ix.size: continue
        dot=cv.boxFilter(stripe[:-shift]*stripe[shift:],cv.CV_32F,(56,16))[:,28]
        peak=max(peak,float(np.max((dot[ix]-mask[ix]*mask[ix+shift])/np.sqrt(v[ix]))))
    return peak


def inspect(path):
    count = frames(SCENE, 'Android')
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    problems, states, hand = {}, [], []
    try:
        if tuple(cap.get(k) for k in (3, 4, 5, 7)) != (780, 1170, 60, count):
            raise ValueError('Unexpected geometry, rate or length')

        def section(start, end):
            cap.set(cv.CAP_PROP_POS_FRAMES, start)
            for i in range(start, end+1):
                ok, image = cap.read()
                if not ok or int(cap.get(cv.CAP_PROP_POS_FRAMES)) != i+1:
                    raise ValueError(f'Cannot decode frame {i}')
                yield i, image

        first = next(section(0, 0))[1]
        last = next(section(count-1, count-1))[1]
        from reaction_first_check import FirstCheck
        entry = FirstCheck()
        for window in ENTRIES:
            for i, image in section(*window):
                entry.update(i, image)
        entry_report = entry.report()
        avatars = []
        for window in ((441,480),(960,1018)):
            previous = 0.
            for i, image in section(*window):
                peak = avatar_repetition(image)
                avatars.append(peak)
                # A copied portrait travels with the list for several frames.
                # Two different people can match by chance on a single one.
                if min(peak, previous) > .96:
                    problems.setdefault(i, []).append('repeated band in avatar')
                previous = peak
        duck = []
        for i, image in section(*DUCK):
            area, dx, dy = duck_flight(image, i)
            duck.append(area)
            if area<320 or dx>11. or dy>12.:
                problems.setdefault(i, []).append('duck missing along flight or on chip')
        # The menu starts earlier on some local captures. Detect the
        # title and wait until the paper reaches the fourth gesture.
        # A fixed first frame would miss a row that briefly shows only
        # one or two gestures on fast openings.
        title = next(section(154, 154))[1][372:404, 200:460]
        for i, image in section(*OPEN):
            q = cv.matchTemplate(image[273:443, 200:460], title, cv.TM_CCOEFF_NORMED)
            y = 273+int(q.argmax())
            paper = image[y+84:y+92, 334:481]
            side = image[y+84:y+92, 45:50]
            shown = ((side.min(2) > 205).mean() > .8 and
                     (paper.min(2) > 204).mean() > .8 and float(q.max()) > .23)
            if not shown and i < 136 and not hand:
                continue
            if not hand:
                first_hand = i
            samples = (hand_saturation(image, y+35, y+114) if i < 136
                       else hand_saturation(image, top=368))
            hand.append(samples)
            for cell, value in enumerate(samples, start=1):
                if value < 190:
                    problems.setdefault(i, []).append(f'hand/{cell} still loading')

        for (start, end), expected in zip(SCROLLS, (-186, -596)):
            previous = None
            offsets, confidence = [], []
            for i, image in section(start, end):
                previous, score, bad = picker(image, previous, i)
                offsets.append(previous)
                confidence.append(score)
                if 145 <= i <= 159:
                    samples = hand_saturation(image)
                    hand.append(samples)
                    for cell, value in enumerate(samples, start=1):
                        if value < 190:
                            bad.append(f'hand/{cell} still loading')
                if i >= 704:
                    for j, y in enumerate((279, 349)):
                        row = image[y-33:y+33, 49:609]
                        for k, tile in enumerate(np.hsplit(row, 8), 1):
                            if (tile.min(2) < 155).sum() < 215:
                                bad.append(f'robot/{8*j+k} still loading')
                if bad:
                    problems.setdefault(i, []).extend(bad)
            if abs(offsets[-1]-expected) > 12:
                problems.setdefault(end, []).append('scroll destination')
            states.append(dict(first=offsets[0], last=offsets[-1],
                               min_alignment=round(min(confidence), 3)))

        gaps, motion, samples = [], [], []
        outside, headers = [], []
        for i, image in section(*RECENT):
            columns = recent_columns(image)
            if len(columns) != 8:
                problems.setdefault(i, []).append('overlap or missing recent reaction')
            else:
                gaps.append(int(min(np.diff(columns))))
                if gaps[-1] < 43:
                    problems.setdefault(i, []).append('recent reaction spacing')
        for i, image in section(*LIFT):
            ink, x, y = chosen(image, i)
            if ink < (540 if i < 740 else 1560 if i < 766 else 4800):
                problems.setdefault(i, []).append('selected reaction missing')
            if i <= 739 and not (558 <= x <= 592 and 317 <= y <= 363):
                problems.setdefault(i, []).append('selected reaction detached')
            if i >= 790 and motion:
                _, px, py = motion[-1]
                if y < py-6 or y-py > 51 or x > px+8 or px-x > 28:
                    problems.setdefault(i, []).append('flight discontinuity')
            if 808 <= i <= 828 and (not 382 <= x <= 410 or not 586 <= y <= 672):
                problems.setdefault(i, []).append('robot not on chip after flight')
            motion.append((ink, x, y))
            if CLOSING[0] <= i <= CLOSING[1]:
                samples.append(fade(image))
            if 782 <= i <= 789:
                # The illuminated robot extends past the right edge of the
                # picker. A panel-shaped crop removes its entire right side.
                b,g,r=cv.split(image[203:355,630:696])
                outside.append(int(((g<112)&(r<133)&(b<160)).sum()))
            if 789 <= i <= 797:
                headers.append(image[116:330, 80:379].copy())
        # The large preview and its burst have cleared. More reactions
        # are still being added on the second line. Measure the selected
        # chip itself and the navy robot screen independently on every
        # tick before the list scroll resumes.
        placement, seated_ink, covered = [], [], []
        regions=[(i,image[490:809,331:510].copy()) for i,image in section(*PLACED)]
        # The native celebratory particles can outlast the flying
        # preview. Start at the final clear chip and work backwards.
        for i, region in reversed(regions):
            b,g,r=cv.split(region.astype('i2'))
            sky=(b>210)&(g>119)&(g<202)&(r<126)&(b-g>38)
            blob=cv.connectedComponentsWithStats(np.uint8(sky))[2][1:]
            chips=[(int(x)+331,int(y)+490,int(w),int(h))
                   for x,y,w,h,n in blob if w>68 and h>30 and n>1500]
            if len(chips)!=1:
                if not placement or i>PLACED[1]-25:
                    problems.setdefault(i, []).append('missing placed reaction')
                    continue
                # When sparks mask the cyan border, the robot display must
                # still occupy the same center on every affected exposure.
                x,y,w,h=placement[0]
                roi=region[y-486:y+h-497,x-320:x-277]
                b,g,r=cv.split(roi.astype('i2'))
                dy,dx=np.where((b>g+4)&(b>r+5)&(g<108)&(r<144)&(b<162))
                covered.append(i)
                if len(dx)<380 or abs(dx.mean()-25.)>7 or abs(dy.mean()-.5*len(roi))>6:
                    problems.setdefault(i, []).append('robot displaced beneath particles')
                continue
            x,y,w,h=chips[0]
            b,g,r=cv.split(region[y-490:y+h-490,x-327:x-269].astype('i2'))
            screen=int(((b>g+4)&(b>r+5)&(g<108)&(r<144)&(b<162)).sum())
            if not (94<=w<=116 and 42<=h<=56 and screen>=480):
                problems.setdefault(i, []).append('missing seated robot')
            if placement and max(abs(a-b) for a,b in zip(chips[0],placement[0]))>2:
                problems.setdefault(i, []).append('placed reaction moved')
            placement.append(chips[0])
            seated_ink.append(screen)
        if outside[-1] < max(450, .75*float(np.median(outside[:7]))):
            problems.setdefault(789, []).append('robot clipped at picker edge')
        # No tap or flying sticker enters this part of the header. A
        # second displacement of the glass produces two copies of the
        # chat title instead of one reveal at fixed screen coordinates.
        errors = []
        for n, observed in enumerate(headers[1:-1], 1):
            phase = n/8.
            phase = phase*phase*(3.-2.*phase)
            expected = cv.addWeighted(headers[0], 1.-phase, headers[-1], phase, 0.)
            error = float(cv.absdiff(expected, observed).mean())
            errors.append(error)
            if error > 6.:
                problems.setdefault(789+n, []).append('header double exposure')
        coverage = np.array(samples)
        high, low = np.median(coverage[:4]), np.median(coverage[-4:])
        if high-low < 2000:
            raise ValueError('Missing emoji rows before closing')
        t = CLOSING[0] + int(np.argmax(coverage < low+.10*(high-low)))
        if abs(t-793) > 2:
            problems.setdefault(t, []).append('close timing')
    finally:
        cap.release()

    pts = timeline(path, count)
    loop = np.array_equal(first, last)
    ok = loop and pts and not problems and entry_report['status']=='ok'
    intervals = (ENTRIES[0], (154, SCROLLS[0][1]), DUCK, ENTRIES[1],
                 (652, SCROLLS[1][1]), LIFT, PLACED)
    return dict(status='ok' if ok else 'inspect', frames=count, loop=loop, pts=pts,
                first=entry_report, avatar_peak=max(avatars), duck_ink_min=min(duck), robot_landing=motion[808-LIFT[0]][1:],
                intervals=intervals, examined=sum(hi-lo+1 for lo, hi in intervals),
                chip_origin=placement[0] if placement else None, particle_frames=sorted(covered),
                min_seated_ink=min(seated_ink, default=0),
                scrolls=states, close_frame=t, release_outside=outside[-1],
                max_header_error=round(max(errors), 2),
                hand_frames=[first_hand, 159], min_recent_spacing=min(gaps, default=0),
                min_selection_ink=min(ink for ink, _, _ in motion),
                min_hand_saturation=np.min(hand, axis=0).round(1).tolist(),
                failed=sorted(problems), issues=problems)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    entries = json.loads((args.review/'clips.json').read_text())['clips']

    def run(code):
        key = f'{code}/Android/{SCENE}'
        digest = None
        try:
            item = entries[key]
            path = args.review/item['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['sha256']:
                raise ValueError('Review digest mismatch')
            result = inspect(path)
        except (KeyError, ValueError, OSError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(pool.map(run, DIRS))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    return int(any(item['status'] != 'ok' for item in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
