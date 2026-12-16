"""Check the moving history beneath Android's floating header against AVD masters.

Run with --review Review-16 --report headers.json after installing takes.
Comparisons use zero-based, inclusive frame intervals. The test checks the
actual phone crop, both between system glyphs and just under the toolbar.
Full-screen menus, page changes and the time spent outside a chat are omitted.
"""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / ".local/locale14/ios/backend"))

import av
import cv2 as cv
import numpy as np

ANDROID = Path(__file__).resolve().parents[3] / '.local/locale14/android'
RETAKEN = {'business_bots', 'translations', 'voice_to_text', 'faster_download'}
WINDOWS = {
    'ai_compose': ((0, 1063),),
    'business_bots': ((171, 411),),
    'effects': ((0, 56), (624, 1049)),
    'faster_download': ((0, 537),),
    'infinite_reactions': ((0, 115), (354, 613), (812, 1003)),
    'quick_replies': ((300, 573),),
    'rich_formatting': ((0, 118), (741, 822)),
    'todo': ((266, 540),),
    'translations': ((0, 191), (304, 515)),
    'voice_to_text': ((0, 655),),
    'wallpapers': ((0, 139), (775, 1028)),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def recorded_list(take):
    profile = read(take/'profile.android.json')
    script = read(take/profile['script'])
    return not (script.get('listClipTop') or
                profile.get('visualClock', {}).get('messageHeaderFade'))


def lift_phases(cut):
    """The native header follows its own source clock throughout the flight."""
    from reaction_lift import flight_pose
    video=cv.VideoCapture(str(cut),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    try:
        video.set(cv.CAP_PROP_POS_FRAMES,801)
        for i in range(801,842):
            ok,frame=video.read()
            if not ok:
                raise ValueError(f'Missing native landing frame {i} in {cut}')
            if flight_pose(frame[:,:,::-1]):
                return dict(arrival=i,first=812,ticks=list(range(812,829)))
    finally:
        video.release()
    raise ValueError(f'No fully loaded robot in {cut}')


def bands(path, windows, n, lift=None):
    # Decode the true frame order. Read the luma plane directly to avoid
    # a full RGB conversion and include each frame once, also across GOPs.
    # A matched native frame may serve consecutive output ticks. Keep
    # the output timeline exhaustive, including every such exposure.
    requested = {}
    for start, end in windows:
        for i in range(start, end+1):
            source = i
            if lift and 0 <= i-lift['first'] < len(lift['ticks']):
                source = lift['ticks'][i-lift['first']]
            requested.setdefault(source, []).append(i)
    with av.open(str(path)) as source:
        stream = source.streams.video[0]
        stream.thread_count = 1
        if (stream.width, stream.height, stream.average_rate, stream.frames) != (780, 1170, 60, n):
            raise ValueError(f'Unexpected geometry, rate or length in {path}')
        count = 0
        for index, f in enumerate(source.decode(stream)):
            if f.pts*f.time_base*60 != index or f.format.name != 'yuv420p':
                raise ValueError(f'Unexpected frame format or timestamp in {path} at {index}')
            if index > windows[-1][1]:
                break
            if index in requested:
                plane = f.planes[0]
                y = np.frombuffer(plane, dtype='u1', count=plane.line_size*238)
                for tick in requested[index]:
                    count += 1
                    yield tick, y.reshape(238, plane.line_size)[:, :780]
        if count != sum(end-start+1 for start, end in windows):
            raise ValueError(f'Missing header exposures in {path}')


def rays(y):
    # Keep the camera and system symbols out of the comparison. Project
    # out gradual changes of wallpaper tint. Preserve letter-size details,
    # sticker edges and the horizontal boundary of a moving message.
    strip = np.hstack((y[13:104, 174:337], y[13:104, 445:608]))
    low = cv.GaussianBlur(strip, (21, 21), 4.)
    return (strip.astype('f')-low)[3:-3:2, 3:-3:2]


def symbols(ref, out, fading, first_exposure):
    if fading:
        # During dismissal of the effects panel the native status icons
        # themselves fade in. Compare their actual ink with the same tick.
        a = ref.astype('f')
        b = out.astype('f')
        a -= cv.GaussianBlur(a, (11, 11), 2.2)
        b -= cv.GaussianBlur(b, (11, 11), 2.2)
        power = np.mean(a*a)
        # Depending on the emulator clock, the first exposed frame can
        # precede native status ink by one tick. Verify that precise empty
        # state, and still require visible marks on the next frame.
        if first_exposure and power <= 7.:
            return np.mean(b*b) <= 7. and np.mean(abs(a-b)) < 1.5
        return power > 7. and np.mean(a*b) > .6*power
    return (cv.absdiff(out, cv.GaussianBlur(out, (11, 11), 2.2)) > 20).sum() >= 60


def registered(block, lost):
    # The two native swipes have been eased to the actual list position.
    # Check the texture at its local phase, including the exposed strip
    # during the reverse scroll. Flat substitutions must fail even if a
    # nearby native frame happens to be empty.
    axis = sorted(block)
    left, right = zip(*(block[i] for i in axis))
    p = np.mean(np.square(left), axis=(1, 2))
    q = np.mean(np.square(right), axis=(1, 2))
    fraction = float(q.sum()/max(.01, p.sum()))
    if p.max() > 3.5 and fraction < .4:
        lost.extend(axis)
    for n, i in enumerate(axis):
        if q[n] <= 3.5:
            continue
        score = max(np.mean(left[j]*right[n])/np.sqrt(p[j]*q[n]+1.e-6)
                    for j in range(max(0, n-8), min(len(axis), n+9)))
        if score < .50:
            lost.append(i)
    return round(fraction, 3)


def channel_return(path):
    # Check the whole return slide, not only the final copied loop frame.
    # One capture stalled on f524 and was still in motion at f538.
    video = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        video.set(cv.CAP_PROP_POS_FRAMES, 513)
        previous = None
        motion = []
        for index in range(513, 540):
            ok, frame = video.read()
            if not ok:
                raise ValueError(f'Truncated channel return at {index}')
            gray = cv.cvtColor(frame[285:1065], cv.COLOR_BGR2GRAY)
            if previous is not None:
                motion.append(round(float(cv.absdiff(previous, gray).mean()), 3))
            previous = gray
        # Active navigation starts at f514 and reaches rest before f535.
        return dict(first=514, last=539, motion=motion,
                    settled=max(motion[:5]) > 20 and min(motion[2:8]) > 3
                    and max(motion[-5:]) < 1.5)
    finally:
        video.release()


def expression_loop(path, raw):
    # A dissolve to the first frame used to double the eyes and mouth
    # of both animated emoji. The cut contains the complete callback at
    # native tick 1080. The quiet frame 1073 is skipped by the grade.
    faces = {'smile': np.s_[651:900, :252], 'frog': np.s_[203:590, 367:737]}
    scores = {face: [] for face in faces}

    def gray(film):
        ok, frame = film.read()
        if not ok:
            raise ValueError('Truncated native AI animation')
        return cv.cvtColor(frame, cv.COLOR_BGR2GRAY)

    def edges(band):
        x = band.astype('f')
        return x - cv.GaussianBlur(x, (15, 15), 2.8)

    def open_video(name):
        return cv.VideoCapture(str(name), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])

    original, graded = open_video(raw), open_video(path)
    try:
        first = gray(graded)
        for film in (original, graded):
            film.set(cv.CAP_PROP_POS_FRAMES, 1064)
        for index in range(1064, 1080):
            if index == 1073:
                gray(original)
            ref, out = gray(original), gray(graded)
            for name, region in faces.items():
                a, b = edges(ref[region]), edges(out[region])
                value = np.mean(a*b) / max(1.e-6, np.sqrt(np.mean(a*a)*np.mean(b*b)))
                scores[name].append(round(float(value), 3))
        return dict(first=1064, last=1079, scores=scores,
                    closed=bool(np.array_equal(first, out)))
    finally:
        original.release()
        graded.release()


def inspect(path, code, scene, root=ANDROID):
    take = root/'takes'/code/scene
    name = f'{scene}.mp4'
    master = root/'masters'/code/name
    native = read(take/'out/master.json')
    count = native['frames']
    if (native['name'], native['lang'], native['sha256']) != (scene, code, digest(master)):
        raise ValueError(f'Mismatched AVD master for {code}/{scene}')
    windows = WINDOWS[scene]
    lift = lift_phases(take/'out/infinite_reactions.android.en.cut.mov') if scene == 'infinite_reactions' else None
    reference = bands(master, windows, count, lift)
    candidate = bands(path, windows, count)
    lost, clocks, boundary, details = [], [], [], []
    swipes = {}
    if scene == 'effects':
        if __package__:
            from .effect_motion_check import glass_bands, picker
        else:
            from effect_motion_check import glass_bands, picker
        sharp, sharp_checked = [], 0
    total = 0
    for (i, a), (j, b) in zip(reference, candidate):
        if i != j:
            raise ValueError(f'Header registration at {code}/{scene} frame {i}/{j}')
        total += 1
        # Substantial signal must be present in the native band. Flat
        # wallpaper or an empty chat is never evidence of missing messages.
        left, right = rays(a), rays(b)
        if scene == 'effects':
            # Reject legible native text in the glass as well as a blank
            # status bar. Foreground rainbow bubbles cross it on 892..948.
            fine = float(np.mean(left*left))
            foreground = (892 <= i <= 948 and
                          max(a[12:105, 174:337].max(), a[12:105, 445:608].max()) > 206)
            if fine > 12. and not foreground:
                sharp_checked += 1
                if float(np.mean(left*right)) > .24*fine:
                    sharp.append(i)
            left, right = glass_bands(a, True), glass_bands(b, False)
        power = float(np.mean(left*left))
        if scene == 'infinite_reactions' and (441 <= i <= 480 or 960 <= i <= 1003):
            swipes.setdefault('up' if i < 960 else 'down', {})[i] = left, right
        elif power > 3.5:
            slope = float(np.mean(left*right))/power
            details.append(slope)
            if slope < .44:
                lost.append(i)
        # The first row of the old list crop crossed y=211. A long,
        # repeated edge there cannot be a single passing bubble boundary.
        if scene == 'faster_download':
            band = b[209:215, 25:740].astype('i2') - a[209:215, 25:740]
            if (np.abs(np.diff(band, axis=0)) > 29).sum(1).max() > 250:
                boundary.append(i)
        # Both clock and Wi-Fi/battery must have visible contrast.
        # The outer edge of the top bezel enters the right-hand sample
        # above the battery. Its black corner is never status-bar ink.
        for left_x, right_x in ((43, 139), (657, 733)):
            yx = np.s_[30:70, left_x:right_x]
            if not symbols(a[yx], b[yx], scene == 'effects' and 624 <= i <= 650, i == 624):
                clocks.append(i)
                break
    if total != sum(end-start+1 for start, end in windows):
        raise ValueError(f'Incomplete comparison for {code}/{scene}')
    texture = {key: registered(data, lost) for key, data in swipes.items()}
    valid = scene not in RETAKEN or recorded_list(take)
    extras = {}
    if lift:
        extras['lift'] = lift
    if scene == 'effects':
        palette = picker(path)
        valid = valid and palette['ok'] and bool(details) and not sharp
        extras['picker'] = palette
        extras['glass'] = dict(excess_detail=sharp, checked=sharp_checked)
    expressions_ok = True
    if scene == 'ai_compose':
        loop = expression_loop(path, take/'out/ai_compose.android.en.cut.mov')
        extras['expressions'] = loop
        expressions_ok = loop['closed'] and all(min(v) >= .90 for v in loop['scores'].values())
    settled = True
    if scene == 'translations':
        slide = channel_return(path)
        extras['channel_return'] = slide
        settled = slide['settled']
    ok = valid and not lost and not clocks and len(boundary) < 8 and expressions_ok and settled
    return dict(status='ok' if ok else 'inspect',
                sha256=digest(path), master_sha256=native['sha256'], list_visible=valid,
                frames=total, intervals=windows, detail_frames=len(details),
                minimum_contrast_retained=round(min(details), 3) if details else None,
                lost=sorted(set(lost)), weak_symbols=clocks, former_crop_edges=boundary,
                swipe_texture=texture, **extras)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--workers', default=2, type=int)
    parser.add_argument('--scene', action='append', choices=sorted(WINDOWS))
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = read(args.review/'clips.json')['clips']
    codes = sorted({ref.split('/')[0] for ref in clips})
    if len(codes) != 20:
        raise ValueError('Expected all 20 languages')
    selected = dict.fromkeys(args.scene or WINDOWS)
    keys = [f'{code}/Android/{key}' for code in codes for key in selected]

    def one(key):
        code, _, scene = key.split('/')
        row = clips[key]
        result = inspect(args.review/row['file'], code, scene)
        if row['sha256'] != result['sha256']:
            raise ValueError(f'Stale output for {key}')
        return key, result

    with ThreadPoolExecutor(max_workers=args.workers) as workers:
        results = dict(workers.map(one, keys))
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    return int(any(row['status'] != 'ok' for row in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
