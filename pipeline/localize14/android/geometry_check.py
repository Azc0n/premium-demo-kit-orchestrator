"""Check localized Android geometry on the encoded videos, including native tap targets.

The tests use only the review folder and the versioned conversation sticker.
Frames are zero-based. Timing and loop checks cover each complete MP4. Pixel
checks apply to the specific intervals recorded in each result.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from continuity import timeline
from scene_spec import DIRS, frames

PAY = 'message_privacy'
AVATAR = 'animated_userpics'
TODO = 'todo'
ARCHIVE = 'advanced_chat_management'
SHARING = 'pm_noforwards'
INTERVALS = {
    PAY: ((91, 130), (250, 389), (530, 530), (597, 674), (838, 960)),
    AVATAR: ((126, 225),),
    # The native sheet starts to dim the chat on frames 28 to 31.
    TODO: ((0, 27), (478, 492), (594, 599)),
    SHARING: ((313, 319), (376, 390), (611, 620), (470, 559)),
    ARCHIVE: ((92, 92), (148, 166), (180, 180), (214, 219), (262, 279)),
}


def read_frame(cap, index):
    if int(cap.get(cv.CAP_PROP_POS_FRAMES)) != index:
        cap.set(cv.CAP_PROP_POS_FRAMES, index)
    ok, frame = cap.read()
    if not ok:
        raise ValueError(f'missing frame {index}')
    return frame


def one_box(mask, predicate, name, i):
    contours, _ = cv.findContours(np.uint8(mask), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    boxes = [box for box in map(cv.boundingRect, contours) if predicate(*box)]
    if len(boxes) != 1:
        raise ValueError(f'f{i} {name} bounds {boxes}')
    return boxes[0]


def button(frame, card, rtl):
    x, y, w, h = card
    b, g, r = cv.split(frame[y+h-89:y+h-17, x:x+w])
    blue = (cv.subtract(b, r) > 84) & (b > 164) & (g > 90) & (r < 112)
    cols = np.flatnonzero(blue.sum(0) > 1)+x
    rows = np.flatnonzero(blue.sum(1) > 1)+y+h-89
    # Inline buttons have a wide gap. Long strings wrap the two buttons
    # onto separate rows, leaving only the centered checkout on the last row.
    labels = [run for run in np.split(cols, np.where(np.diff(cols) > 41)[0]+1)
              if len(run) > 10]
    if not len(rows) or len(labels) not in (1, 2):
        raise ValueError('missing payment action')
    target = labels[0 if rtl else -1]
    if rows[-1] > y+h-25 or rows[0] < y+h-84 or len(target) < 65:
        raise ValueError('cut payment action')
    return (float(target[0]+target[-1])/2, float(rows[0]+rows[-1])/2)


def ring(frame, i):
    b, g, r = cv.split(frame)
    pale = (cv.subtract(b, r) > 15) & (b > 212) & (r > 174) & (r < 243) & (g > 196)
    x, y, w, h = one_box(pale, lambda x, y, w, h: 108 <= w <= 145 and 105 <= h <= 130,
                         'tap', i)
    # A very small part of a ring may extend onto the dimmed wallpaper.
    return x+w/2, y+61


def payment(cap, code):
    rtl = code in ('ar', 'he', 'fa')
    failed = []
    # A static lock and a frozen open lock both fail this test. The shackle
    # swings open once and must land in its own original silhouette.
    lock = []
    for i in range(91, 131):
        tile = read_frame(cap, i)[496:607, 352:428, 1]
        if i == 91:
            original = tile.copy()
        lock.append(float(cv.absdiff(original, tile).mean()))
    if max(lock) < 8. or lock[-1] > 3.5:
        failed.append(130)
    for i in range(250, 390):
        f = read_frame(cap, i)
        b, g, r = cv.split(f[766:996, 212:535])
        gold = (cv.subtract(r, b) > 56) & (cv.subtract(g, b) > 24) & (r > 180)
        if gold.sum() > 38:
            failed.append(i)
        if code == 'ru' and i == 274:
            star = f[852:883, 348:383]
            if (cv.subtract(star[:, :, 0], star[:, :, 2]) > 72).sum() < 110:
                failed.append(i)
    smiley = np.s_[1078:1141, 31:94]
    icon = read_frame(cap, 530)[smiley].copy()
    card = None
    for i in range(597, 675):
        f = read_frame(cap, i)
        x, y, w, h = one_box(f[310:985, :, 1] > 202,
                             lambda x, y, w, h: w > 600 and h > 350, 'card', i)
        y += 310
        if card is None:
            card = x, y, w, h
            if not (abs(x+w/2-390) <= 2 and 422 <= h <= 605 and y+h < 970):
                raise ValueError(f'payment dialog geometry {card}')
            dark = np.flatnonzero((f[y:y+120, x+45:x+w-45, 1] < 120).sum(1) > 8)
            if not dark.size or not 32 <= dark[0] <= 82:
                raise ValueError('cut payment title')
            pay_button = button(f, card, rtl)
            b, g, r = cv.split(f[208:360])
            chip = (cv.subtract(b, r) > 7) & (r < 70)
            a, top, width, height = one_box(
                chip, lambda x, y, w, h: w > 190 and h > 75, 'balance', i)
            top += 208
            if y-top-height < 22 or top < 213 or abs(a+width/2-390) > 4:
                raise ValueError('balance overlaps dialog or header')
            balance = a, top, width, height
        if max(abs(v-u) for v, u in zip(card, (x, y, w, h))) > 2:
            raise ValueError(f'payment card moved at f{i}')
        if i == 630:
            check_tap = ring(f, i)
        if i == 652:
            b, g, r = cv.split(f[y:y+h, x:x+w])
            blue = np.uint8((cv.subtract(b, r) > 86) & (g > 99) & (r < 140) & (b > 168))
            stats = cv.connectedComponentsWithStats(blue)[2][1:]
            checks = [(x+float(cx+cw/2), y+float(cy+ch/2)) for cx, cy, cw, ch, area in stats
                      if 26 <= cw <= 45 and 25 <= ch <= 45 and area > 460]
            if len(checks) != 1 or (checks[0][0] > 390) != rtl:
                raise ValueError(f'checkbox bounds {checks}')
        if i == 674:
            pay_tap = ring(f, i)
    errors = [round(float(np.linalg.norm(np.subtract(a, b))), 2)
              for a, b in ((check_tap, checks[0]), (pay_tap, pay_button))]
    failed.extend(i for i, error in zip((630, 674), errors) if error > 7.)
    drift = []
    for i in range(838, 961):
        frame = read_frame(cap, i)
        sample = frame[smiley]
        if i == 960:
            # The final bezel compositor begins the exit after f959.
            # Register the icon on the receding face for this first tick.
            patch = frame[1076:1143, 29:96]
            match = cv.matchTemplate(patch, icon, cv.TM_CCOEFF_NORMED)
            x, y = cv.minMaxLoc(match)[3]
            sample = patch[y:y+63, x:x+63]
        mae = float(cv.absdiff(sample, icon).mean())
        if mae > 4.5:
            failed.append(i)
        drift.append(mae)
    return dict(card=card, balance=balance, checkbox=checks[0], action=pay_button,
                taps=[check_tap, pay_tap], tap_errors_px=errors, lock_peak=round(max(lock), 2),
                lock_return=round(lock[-1], 2), smiley_mae=round(max(drift), 2), failed=failed)


def sticker_reference():
    from rlottie_python import LottieAnimation
    src = HERE.parents[1]/'assets/originals/animated_userpics/avatar-conversation.tgs'
    animation = LottieAnimation.from_tgs(str(src))
    result = {}
    for tick in range(5, 110):
        image = animation.render_pillow_frame(tick, width=780, height=780)
        raw = cv.resize(np.asarray(image), (390, 390), interpolation=cv.INTER_AREA)
        # Exclude the native antialiased rim. Undo premultiplication.
        tile = raw[7:-7, 7:-7].astype('f')
        rgb = np.clip(tile[:, :, :3]*(255./np.maximum(1., tile[:, :, 3:])), 0, 255)
        result[tick] = np.uint8(.5+rgb[:, :, ::-1])
    return result


def conversation(cap, reference):
    # f225 is the first unretouched chat exposure. Locate the sticker in
    # that image and fit the last phase there, then run its clock backwards.
    native = read_frame(cap, 225)
    area = native[525:1132, 269:766]
    white = (area.min(2) > 209) & (area[:, :, 1] > 218)
    x, y, w, h = one_box(white, lambda x, y, w, h: 386 <= w <= 393 and 386 <= h <= 393,
                         'chat sticker', 225)
    x += 269
    y += 525
    tile = np.s_[y+7:y+383, x+7:x+383]
    stamp = np.s_[y-37:y-3, x:x+390]
    _, end = min((cv.absdiff(native[tile], reference[t]).mean(), t) for t in range(104, 110))
    failed, errors, background = [], [], []
    for i in range(126, 226):
        f = read_frame(cap, i)
        mae = float(cv.absdiff(f[tile], reference[end+i-225]).mean())
        delta = float(cv.absdiff(f[stamp], native[stamp]).mean())
        # The opening push resolves in a short crossfade. From f135 only a
        # single TGS exposure and the intact timestamp above it should remain.
        if mae > (12. if i < 135 else 6.8) or delta > (9. if i < 135 else 3.):
            failed.append(i)
        errors.append(mae)
        background.append(delta)
    return dict(sticker=[x, y, w, h], tick_at_225=end, failed=failed,
                worst_sticker_mae=round(max(errors[9:]), 2),
                worst_timestamp_mae=round(max(background[9:]), 2))


def service_rows(frame, count):
    # Locate colored capsules independently of the renderer. Text and
    # stickers are excluded from the interior color measurements.
    top = 498 if count == 5 else 929
    roi = frame[top:1064]
    mask = cv.inRange(roi, (52, 43, 53), (170, 118, 204))
    # The surrounding wallpaper also has narrow rose outlines.
    fill = cv.morphologyEx(mask, cv.MORPH_OPEN, np.ones((5, 5), 'u1'))
    closed = cv.morphologyEx(fill, cv.MORPH_CLOSE, np.ones((7, 19), 'u1'))
    contours, _ = cv.findContours(closed, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    color = []
    for contour in contours:
        x, y, w, h = cv.boundingRect(contour)
        if not (149 <= w <= 780 and 38 <= h <= 120 and abs(x+w/2-390) <= 20):
            continue
        inside = np.zeros((h, w), 'u1')
        cv.drawContours(inside, [contour], -1, 1, -1, offset=(-x, -y))
        core = cv.erode(inside, np.ones((7, 7), 'u1'), borderType=cv.BORDER_CONSTANT, borderValue=0)
        pixels = roi[y:y+h, x:x+w][(core > 0) & (mask[y:y+h, x:x+w] != 0)]
        if pixels.size:
            # The rose tint shifts towards violet on the right of wide rows.
            # In that region red alone can dip below 149, but the diffused
            # surface is still much bluer and more saturated than the
            # undiffused 60% wallpaper (B <= 125, B-G typically 20..26).
            b, g, r = pixels.astype('i2').T
            violet = (r >= 132) & (b >= 134) & (b-g >= 36)
            native = (b < 129) | ((r < 149) & ~violet)
            color.append(float(np.mean(native)))
    return len(color), max(color, default=1.)


def service_test(cap, scene):
    expected = 5 if scene == TODO else 1
    intervals = INTERVALS[scene][1:2] if scene == TODO else INTERVALS[scene][:3]
    worst = 0.
    failed = []
    for start, stop in intervals:
        for i in range(start, stop+1):
            count, fraction = service_rows(read_frame(cap, i), expected)
            if count != expected or fraction > .05:
                failed.append(i)
            worst = max(worst, fraction)
    return dict(failed=failed, service_rows=expected, worst_native_fraction=round(worst, 4))


def menu_edges(cap):
    """Right edge of the message menu while two of its rows turn to dust."""
    edges = []
    for i in range(470, 560):
        area = read_frame(cap, i)[126:196, :, 1].astype('f')
        # The white menu meets the dimmed header in one steep step on most
        # rows. The header itself ends in another one at x=663.
        step = np.diff(np.median(area, axis=0))[250:640]
        edges.append(int(step.argmin())+250)
    return edges


def archive(cap):
    home = read_frame(cap, 92)[324:364, :438, 1].copy()
    away = read_frame(cap, 180)[324:364, :438, 1].copy()
    errors, scores, failed = [], [], []
    for start, stop in (INTERVALS[ARCHIVE][1], *INTERVALS[ARCHIVE][3:]):
        ref = home if start >= 262 else away
        cols = np.flatnonzero((ref < 190).sum(0) > 2)
        labels = [group for group in np.split(cols, np.where(np.diff(cols) > 18)[0]+1)
                  if len(group) > 6]
        if len(labels) < 2 or labels[0][0] < 38:
            raise ValueError('missing or clipped first folder')
        target = labels[0 if start >= 262 else 1]
        left = int(target[0])-2
        template = ref[:, left:target[-1]+3]
        for i in range(start, stop+1):
            frame = read_frame(cap, i)[324:364, :438, 1]
            match = cv.matchTemplate(frame, template, cv.TM_CCOEFF_NORMED)[0]
            error = abs(int(match.argmax())-left)
            score = float(match.max())
            if error > 2 or score < .89:
                failed.append(i)
            errors.append(error)
            scores.append(score)
    return dict(max_landing_error_px=max(errors), worst_correlation=round(min(scores), 4),
                failed=failed)


def today(cap):
    # On a settled divider the whole localized width must have the same
    # rose tint. A dark native strip indicates a misplaced narrower overlay.
    anchor, failed, worst = None, [], 0.
    for start, stop in INTERVALS[TODO][::2]:
        for i in range(start, stop+1):
            f = read_frame(cap, i)
            b, g, r = cv.split(f[282:442, 248:532])
            x, y, w, h = one_box((g < 108) & (b < 185),
                                  lambda x, y, w, h: w > 55 and 38 <= h <= 48, 'Today', i)
            box = (x+248, y+282, w, h)
            if anchor is None:
                anchor = box
            crop = np.s_[y+5:y+h-5, x+9:x+w-9]
            fill = r[crop][g[crop] < 137]
            if not fill.size:
                raise ValueError(f'f{i} missing Today tint')
            untinted = float((fill < 153).mean())
            worst = max(worst, untinted)
            if (untinted > .035 or abs(x+w/2-142) > 3
                    or max(abs(a-b) for a, b in zip(anchor, box)) > 3):
                failed.append(i)
    return dict(date=anchor, worst_untinted_fraction=round(worst, 4), failed=failed)


def inspect(path, code, scene, reference):
    count = frames(scene, 'Android')
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        if [cap.get(i) for i in (3, 4, 5, 7)] != [780, 1170, 60, count]:
            raise ValueError('unexpected dimensions, clock or length')
        first = read_frame(cap, 0)
        if scene == PAY:
            result = payment(cap, code)
        elif scene == AVATAR:
            result = conversation(cap, reference)
        elif scene == ARCHIVE:
            result = archive(cap)
        elif scene == SHARING:
            result = service_test(cap, scene)
            edges = menu_edges(cap)
            result['menu_right_px'] = [min(edges), max(edges)]
            if max(edges)-min(edges) > 1:
                result['failed'].extend(470+i for i, x in enumerate(edges) if abs(x-edges[0]) > 1)
        else:
            result = today(cap)
            service = service_test(cap, scene)
            result['failed'] = sorted(result['failed']+service.pop('failed'))
            result.update(service)
        loop = np.array_equal(first, read_frame(cap, count-1))
    finally:
        cap.release()
    pts = timeline(path, count)
    ok = pts and loop and not result['failed']
    intervals = INTERVALS[scene]
    return dict(status='ok' if ok else 'inspect', loop=loop, pts=pts, frames=count,
                intervals=intervals, examined=sum(b-a+1 for a, b in intervals), **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--scene', choices=INTERVALS, action='append')
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review/'clips.json').read_text())['clips']
    scenes = args.scene or list(INTERVALS)
    reference = sticker_reference() if AVATAR in scenes else None

    def run(item):
        code, scene = item
        key = f'{code}/Android/{scene}'
        digest = None
        try:
            clip = clips[key]
            path = args.review/clip['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != clip['sha256']:
                raise ValueError('review digest mismatch')
            result = inspect(path, code, scene, reference)
        except (KeyError, ValueError, OSError, cv.error) as error:
            result = dict(status='inspect', error=str(error))
        return key, dict(sha256=digest, **result)

    with ThreadPoolExecutor(args.workers) as pool:
        data = dict(pool.map(run, ((c, s) for s in scenes for c in DIRS)))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(data, indent=2)+'\n')
    return int(any(entry['status'] != 'ok' for entry in data.values()))


if __name__ == '__main__':
    raise SystemExit(main())
