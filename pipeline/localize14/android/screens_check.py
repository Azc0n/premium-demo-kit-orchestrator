"""Check the Review 17 fixes of the Android profile, picker, link and checklist scenes.

Every test reads an encoded MP4, with or without the device mask. Frame
numbers are zero-based. A passed test covers only the trait it measures.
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
sys.path.insert(0, str(HERE))
from scene_spec import DIRS, frames
import status_icons

ROOT = HERE.parents[2]


class Film:
    def __init__(self, path):
        self.movie = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
        self.count = int(self.movie.get(cv.CAP_PROP_FRAME_COUNT))

    def __call__(self, first, last=None):
        """One frame, or an iterator over an inclusive interval."""
        self.movie.set(cv.CAP_PROP_POS_FRAMES, first)
        if last is None:
            return self.read(first)
        return ((i, self.read(i)) for i in range(first, last+1))

    def read(self, i):
        ok, frame = self.movie.read()
        if not ok:
            raise ValueError(f'missing frame {i}')
        return frame


def empty_cells(frame, english, rows, shift=0):
    """Emoji drawn in the English grid and absent from this one, as column and row of their centers."""
    ink = [np.uint8(f[slice(*rows)].min(2) < 222) for f in (english, frame)]
    groups = cv.connectedComponentsWithStats(cv.dilate(ink[0], np.ones((7, 7), 'u1')))[2][1:]
    empty = []
    for x, y, w, h, n in groups:
        if w < 24 or h < 24 or w > 110 or h > 110:
            continue
        there = int(ink[0][y:y+h, x:x+w].sum())
        left = max(0, x+shift)
        here = int(ink[1][y:y+h, left:max(left, x+shift+w)].sum())
        if here < .3*there:
            empty.append([int(x+shift+w/2), int(rows[0]+y+h/2)])
    return empty


def picker_shift(frame, english):
    """Horizontal offset of the status picker, which follows the length of the name."""
    strip = english[426:478, 250:690]
    score = cv.matchTemplate(frame[426:478], strip, cv.TM_CCOEFF_NORMED)[0]
    if score.max() < .8:
        raise ValueError('picker tabs do not match')
    return int(score.argmax())-250


def article(film):
    """The flag keeps one size from the new heading to the first scroll."""
    sizes = []
    for i, f in film(246, 298):
        if i % 4:
            continue
        area = f[225:470, 24:760]
        hsv = cv.cvtColor(area, cv.COLOR_BGR2HSV)
        red = cv.inRange(hsv, (0, 150, 120), (8, 255, 255)) | cv.inRange(hsv, (172, 150, 120), (180, 255, 255))
        green = cv.inRange(hsv, (50, 110, 60), (85, 255, 255))
        rows = np.flatnonzero((red | green).any(1))
        sizes.append(int(np.ptp(rows))+1 if len(rows) else 0)
    failed = [] if min(sizes) >= 24 and max(sizes)-min(sizes) <= 3 else [246]
    return dict(failed=failed, flag_px=[min(sizes), max(sizes)])


def reactions(film):
    """Both chips hold one picture through the six name colors."""
    still = film(70)
    blue = cv.inRange(still[560:900, 120:560], (246, 232, 214), (255, 248, 236))
    stats = cv.connectedComponentsWithStats(cv.morphologyEx(blue, cv.MORPH_CLOSE, np.ones((5, 3), 'u1')))[2][1:]
    chips = [(x+120, y+560, w, h) for x, y, w, h, n in stats if 60 < w < 130 and 34 < h < 60]
    if len(chips) != 2:
        raise ValueError(f'reaction chips {chips}')
    # The icons themselves come from the same files as on iOS.
    likeness = []
    for (x, y, w, h), name in zip(sorted(chips), ('Fire.webp', 'Star_Eyes.webp')):
        source = next((ROOT/'pipeline/assets/emoji').glob('REACTIONS*/REACTIONS*/*/*/*/'+name))
        art = cv.imread(str(source), cv.IMREAD_UNCHANGED).astype('f')
        paper = np.median(still[y+4:y+h-4, x+w-16:x+w-10], axis=(0, 1))
        art = np.float32(art[..., :3]*art[..., 3:]/255.+paper*(1.-art[..., 3:]/255.))
        tile = still[y-3:y+h+3, x-2:x+w*2//3].astype('f')
        likeness.append(max(float(cv.matchTemplate(tile, cv.resize(art, (n, n), interpolation=cv.INTER_AREA),
                                                   cv.TM_CCOEFF_NORMED).max()) for n in range(36, 58)))
    failed, worst = [] if min(likeness) > .9 else [70], 0.
    for i, f in film(60, 185):
        for x, y, w, h in chips:
            icon = np.s_[y+2:y+h-2, x+4:x+w//2]
            delta = float(cv.absdiff(f[icon], still[icon]).mean())
            worst = max(worst, delta)
            if delta > 3.:
                failed.append(i)
    # The blue profile page must not show through the card before its slide.
    for i in (190, 206):
        b, g, r = film(i)[180:720, 560:780].astype('i2').transpose(2, 0, 1)
        page = (b-r > 35) & (b > 120) & (b < 200) & (np.abs(g-b) < 60)
        if page.sum(0).max() > 60:
            failed.append(i)
    return dict(failed=sorted(set(failed)), max_icon_change=round(worst, 2), likeness=np.round(likeness, 3).tolist())


def first_card(film):
    """The first appearance card has round shoulders and no rule above its label."""
    f = film(497).astype('i2')
    column = f[450:760, 300:480].mean((1, 2))
    white = np.flatnonzero(column > 250)
    if not len(white):
        raise ValueError('missing first card')
    top = 450+int(white[0])
    body = f[top+3:top+28, 120:660].mean(2)
    rule = float(body.mean()-body.mean(1).min())
    corner = float(f[top+3:top+6, 24:29].mean())
    failed = [497] if rule > 1.2 or corner > 246 else []
    return dict(failed=failed, card_top=top, darkest_row=round(rule, 2), corner=round(corner, 1))


def status(film, english):
    """A light shade under the picker and one state of the speaking member."""
    base = film(40)[900, 8:20].mean()
    levels = [float(f[900, 8:20].mean()/base) for i, f in film(50, 130) if i % 2 == 0]
    tone = []
    for i, f in film(930, 1130):
        if i % 2:
            continue
        line = f[296:334, 90:420]
        b, g, r = line.astype('i2').transpose(2, 0, 1)
        green = int(((g-b > 45) & (g-r > 45)).sum())
        blue = int(((b-r > 70) & (b-g > 20) & (b > 130)).sum())
        tone.append((i, green, blue))
    # The burst over the first rows hides the line for a moment.
    failed = [i for i, green, blue in tone if i >= 1060 and (green < 60 or blue > 40)]
    if min(levels) < .74:
        failed.append(50+2*int(np.argmin(levels)))
    # Recent statuses on both openings, then the pack under them.
    cells = {}
    for i, rows in ((249, (570, 960)), (75, (570, 890)), (299, (560, 830)), (405, (520, 975))):
        pair = film(i), english(i)
        cells[i] = empty_cells(*pair, rows, picker_shift(*pair))
        if cells[i]:
            failed.append(i)
    return dict(failed=failed, empty_cells=cells, min_backdrop=round(min(levels), 3),
                speaking=[min(g for _, g, _ in tone), max(b for i, _, b in tone if i >= 1060)])


def caret(film, english):
    """The insertion bar blinks once per second while the composer is in focus."""
    shown = []
    for i, f in film(100, 330):
        strip = f[500:660, 90:660].astype('i2')
        bar = (strip[..., 0]-strip[..., 2] > 110) & (strip[..., 0] > 200) & (strip[..., 1] > 120) & (strip[..., 1] < 190)
        column = bar.sum(0)
        shown.append(bool((column > 26).any()))
    changes = np.flatnonzero(np.diff(np.array(shown, 'i1')))
    # A tap circle has the same blue. Count complete dark spells only.
    off = [int(b-a) for a, b in zip(changes, changes[1:]) if not shown[a+1]]
    dark = [n for n in off if 18 <= n <= 46]
    cells = {i: empty_cells(film(i), english(i), (710, 1000)) for i in (170, 215, 270, 325, 395)}
    failed = ([] if len(dark) >= 2 else [100])+[i for i, found in cells.items() if found]
    return dict(failed=failed, hidden_spells=off, empty_cells=cells)


def link_card(film):
    """The tint of the card is settled while its chat is still sliding in."""
    settled = film(130)
    failed, worst = [], 0.
    white = cv.dilate(np.uint8(settled.min(2) > 205), np.ones((9, 9), 'u1'))
    for i, f in film(88, 112):
        area = np.s_[430:830, 175:605]
        keep = white[area] == 0
        delta = float(cv.absdiff(cv.GaussianBlur(f[area], (0, 0), 3), cv.GaussianBlur(settled[area], (0, 0), 3)).max(2)[keep].mean())
        worst = max(worst, delta)
        if delta > 5.:
            failed.append(i)
    return dict(failed=failed, max_tint_change=round(worst, 2))


def lock(film):
    """The large iOS lock opens once and closes before the flip."""
    def picture(i):
        f = film(i)
        return np.uint8(f[380:700, 250:530].min(2) > 225)
    closed, opened, again = picture(480), picture(530), picture(562)
    change = float(cv.absdiff(closed, opened).mean()*closed.size)
    back = float(cv.absdiff(closed, again).mean()*closed.size)
    failed = []
    if closed.sum() < 5000 or change < 350:
        failed.append(530)
    if back > 160:
        failed.append(562)
    return dict(failed=failed, opened_px=int(change), closed_px=int(back))


def checklist(film):
    """The sheet rises to the top of the screen in one direction."""
    def edge(f):
        strip = f[:400, 500:590].astype('i2')
        flat = ((strip.min(2) > 224) & (np.ptp(strip, axis=2) < 8)).mean(1) > .8
        return next((int(y) for y in np.flatnonzero(flat) if flat[y:y+7].all()), None)
    rows = {i: edge(f) for i, f in film(98, 140)}
    values = [rows[i] for i in sorted(rows)]
    failed = [i for i, y in rows.items() if y is None]
    if not failed:
        step = np.diff(values)
        failed += [99+int(k) for k in np.flatnonzero((step > 2) | (step < -32))]
        if values[-1] > 3:
            failed.append(140)
    return dict(failed=failed, sheet_top=values)


# A still frame on a second screen of each scene, for the system bar.
RESTING = dict(rich_formatting=420, peer_colors=150, gifts=570, emoji_status=150,
               business_links=160, message_privacy_legacy=480, todo=200)
CHECKS = dict(rich_formatting=article, peer_colors=reactions, gifts=first_card, emoji_status=status,
              animated_emoji=caret, business_links=link_card, message_privacy_legacy=lock, todo=checklist)


def measure(path, scene, reference):
    film = Film(path)
    english = Film(reference)
    try:
        if film.count != frames(scene, 'Android'):
            raise ValueError(f'{film.count} frames')
        check = CHECKS[scene]
        result = check(film, english) if check in (status, caret) else check(film)
        # The lower crop of the keyboard scene has no system bar.
        if scene in RESTING:
            result['failed'] += [i for i in (0, RESTING[scene]) if status_icons.faulty(film(i))]
        return dict(status='inspect' if result['failed'] else 'ok', **result)
    except (ValueError, cv.error) as error:
        return dict(status='inspect', error=str(error))
    finally:
        film.movie.release()
        english.movie.release()


def graded(code, scene):
    work = ROOT/'.local/locale14'
    return (work/'english/Android' if code == 'en' else work/'graded/android'/code)/(scene+'.mp4')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, help='Delivered review with clips.json. Default: graded clips before the mask')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--lang', nargs='*', default=list(DIRS), choices=list(DIRS))
    parser.add_argument('--scene', nargs='*', default=list(CHECKS), choices=list(CHECKS))
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review/'clips.json').read_text())['clips'] if args.review else None

    def one(job):
        code, scene = job
        key = f'{code}/Android/{scene}'
        path = args.review/clips[key]['file'] if clips else graded(code, scene)
        if not path.is_file():
            return key, dict(status='inspect', error='missing clip')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if clips and digest != clips[key]['sha256']:
            return key, dict(status='inspect', error='review digest mismatch')
        reference = args.review/clips[f'en/Android/{scene}']['file'] if clips else graded('en', scene)
        return key, dict(sha256=digest, **measure(path, scene, reference))

    jobs = [(code, scene) for scene in args.scene for code in args.lang]
    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(pool.map(one, jobs))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    bad = [key for key, row in results.items() if row['status'] != 'ok']
    print(len(results), 'checked, inspect', bad)
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
