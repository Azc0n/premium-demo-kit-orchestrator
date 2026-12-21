"""Compare the continuous English voice-to-text export with Marat's generated iOS clip."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


# Reference frame, crop on a 360 × 540 grid and allowed vertical travel.
# Only the reference uses frame numbers. In the export, find each message
# from its contents so that changes to the pacing and return are allowed.
MARKS = {
    'sauces': (0, (88, 257, 335, 275), 18),
    'recording_voice': (47, (149, 80, 234, 93), 6),
    'incoming_voice': (114, (65, 434, 222, 465), 44),
    'incoming_text': (208, (17, 442, 218, 478), 42),
    'round_video': (248, (68, 308, 168, 412), 55),
    'video_text': (367, (17, 400, 219, 457), 96),
    'slide_to_cancel': (367, (132, 505, 233, 525), 9),
    'sent_voice': (470, (200, 436, 307, 466), 42),
    'sent_text': (591, (147, 424, 290, 443), 50),
    'thumb_and_avatar': (591, (152, 453, 201, 485), 24),
    'return': (0, (88, 257, 335, 275), 18),
}


def frames(path, reference):
    with av.open(str(path)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'{path.name}: off-clock sample at {i}')
            if not reference and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected a 720 × 1080 export')
            yield cv.resize(frame.to_ndarray(format='gray'), (360, 540), interpolation=cv.INTER_AREA)


def similarity(image, name, anchors):
    i, (x, y, right, bottom), margin = MARKS[name]
    target = anchors[i][y:bottom, x:right]
    area = image[max(0, y-margin):bottom+margin, max(0, x-25):right+25]
    return float(cv.matchTemplate(area, target, cv.TM_CCOEFF_NORMED).max())


def measure(path, anchors, reference=False):
    found, runs, peaks = {}, dict.fromkeys(MARKS, 0), dict.fromkeys(MARKS, 0.)
    # Watch the video transcript and recorder independently. The two
    # native animations can overlap as the circle changes to a thumbnail.
    for i, image in enumerate(frames(path, reference)):
        if i == 0:
            opening = image
        for name in MARKS:
            if name in found or (name == 'return' and 'thumb_and_avatar' not in found):
                continue
            score = similarity(image, name, anchors)
            peaks[name] = max(score, peaks[name])
            runs[name] = runs[name] + 1 if score > .63 else 0
            if runs[name] == 3:
                found[name] = i - 2
    missing = {name: round(peaks[name], 3) for name in MARKS if name not in found}
    if missing:
        raise ValueError(f'{path.name}: missing landmarks and peak correlations {missing}, found {found}')
    sequence = [found[key] for key in MARKS if key != 'slide_to_cancel']
    if (sequence != sorted(sequence) or found['sauces'] != 0
            or not found['round_video'] < found['slide_to_cancel'] < found['sent_voice']):
        raise ValueError(f'Unexpected message order: {found}')
    delta = cv.absdiff(opening, image)
    seam = {name: round(float(patch.mean()), 3) for name, patch in (
        ('header', delta[50:98, 97:262]), ('photo', delta[102:300, 85:345]),
        ('sticker', delta[310:485, 20:170]), ('composer', delta[496:534, 11:350]))}
    if max(seam.values()) > 6:
        raise ValueError(f'Chat did not return to its opening state: {seam}')
    return dict(frames=i+1, first_visible=found, seam_mae=seam)


def live_controls(video, report):
    """Measure the real arrow glyph at rest, during focus and on touch-down."""
    if (not report.get('direct_capture') or report['artwork']
            or 'motion_resampled' in report['clock']):
        raise ValueError('Expected a timestamp-only take without export artwork')
    contacts = report['contacts']
    if not report['rings_enabled'] or [c['kind'] for c in contacts] != ['tap', 'tap', 'press', 'tap']:
        raise ValueError('Expected visible markers for three transcription taps and the mic hold')
    for contact, tap in zip(contacts, report['taps']):
        first = round(tap['t'] * 60)
        last = first + round(tap.get('hold', 0) * 60)
        if (contact['frame'] != first or not contact['first'] < first <= last < contact['last']
                or any(abs(contact[axis] - tap[axis] * 720 / 402) > 1 for axis in ('x', 'y'))):
            raise ValueError(f'Touch marker missed the live control at frame {first}')
    taps = [tap for tap in report['taps'] if tap['kind'] == 'tap']
    if len(taps) != 3:
        raise ValueError('Expected three transcription taps')
    focus = round(report['voice_chat']['hint'][0] * 60)
    widths = [{} for _ in taps]
    with av.open(str(video)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            for k, tap in enumerate(taps):
                t = round(tap['t'] * 60)
                if (focus if k == 0 else t - 8) <= i <= t + 10:
                    x, y = [round(tap[axis] * 720 / 402) for axis in ('x', 'y')]
                    roi = frame.to_ndarray(format='gray')[y-13:y+14, x-21:x+22]
                    ink = roi > 207 if k == 1 else roi < 164
                    columns = np.flatnonzero(ink.sum(axis=0) >= 2)
                    widths[k][i] = int(np.ptp(columns)) + 1 if columns.size else 0
            if i > round(taps[-1]['t'] * 60) + 10:
                break
    result = []
    for k, series in enumerate(widths):
        t = round(taps[k]['t'] * 60)
        rest = int(np.median([series[i] for i in range(t-6, t)]))
        pressed = min(series[i] for i in range(t+1, t+9))
        if not (28 <= rest <= 37 and 22 <= pressed <= rest - 3):
            raise ValueError(f'Check press {k+1}: {series}')
        result.append(dict(rest=rest, pressed=pressed))
    result[0]['focus'] = max(widths[0].values())
    if result[0]['focus'] < result[0]['rest'] + 4:
        raise ValueError('Missing live button emphasis')
    return result


def player_colors(rgb):
    # The two 44 pt play disks flank a white triangle and a cut-out.
    # Only measure solid interior pixels, away from antialiased edges.
    colors = []
    r, g, b = cv.split(rgb.astype(np.int16))
    purple = (b-r > 22) & (b-g > 45) & (g < 154)
    _, labels, stats, _ = cv.connectedComponentsWithStats(purple.astype(np.uint8))
    for label, (x, y, w, h, area) in enumerate(stats[1:], 1):
        if 72 <= w <= 86 and 72 <= h <= 86 and area > 3200:
            patch = rgb[y:y+h, x:x+w]
            mask = (labels[y:y+h, x:x+w] == label).astype(np.uint8)
            inside = cv.erode(mask, np.ones((9, 9), np.uint8), borderValue=0)
            colors.append(np.median(patch[inside != 0], axis=0).astype(int))
    if len(colors) != 2:
        raise ValueError(f'Expected two visible voice play controls, got {len(colors)}')
    return colors


def check_motion(video, marks):
    """Track the open round video and the single yellow thumb in the English layout."""
    steps, widths, heights = [], [], []
    # Sample before, during and after transcription, then during the reaction.
    samples = [marks['sent_voice'] + 22, marks['sent_voice'] + 85,
               marks['sent_text'] + 12, marks['thumb_and_avatar'] + 16]
    accents = []
    previous = None
    with av.open(str(video)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if marks['round_video'] + 16 <= i < marks['video_text'] - 15:
                # Inside the circle, away from its controls and the tap indicator.
                face = frame.to_ndarray(format='gray')[610:835, 120:342]
                if previous is not None:
                    steps.append(float(cv.absdiff(face, previous).mean()))
                previous = face
            if i in samples:
                incoming, outgoing = player_colors(frame.to_ndarray(format='rgb24', src_colorspace='ITU709'))
                delta = int(np.abs(incoming - outgoing).max())
                if delta > 4:
                    raise ValueError(f'Voice accent mismatch at frame {i}: {incoming} vs {outgoing}')
                accents.append(dict(frame=i, incoming=incoming.tolist(), outgoing=outgoing.tolist()))
            age = i - marks['thumb_and_avatar']
            if age >= 60:
                break
            if age >= 0:
                rgb = frame.to_ndarray(format='rgb24')[879:982, 280:354]
                r, g, b = cv.split(rgb.astype(np.int16))
                yellow = (r > 207) & (g > 114) & (r - b > 93) & (r - g < 121)
                blobs = cv.connectedComponentsWithStats(yellow.astype(np.uint8))[2][1:]
                _, w, h = max(((area, int(w), int(h)) for x, y, w, h, area in blobs
                               if area > 30), default=(0, 0, 0))
                widths.append(w)
                heights.append(h)
    if not steps or max(steps) > 18:
        raise ValueError(f'Round video restarted during transcription: {max(steps, default=None)}')
    # The unmodified TGS goes from a closed fist to a raised thumb.
    # Measure that change in silhouette instead of demanding a larger sprite.
    if (len(widths) != 60 or max(widths) > 32 or not 18 <= widths[-1] <= 27
            or max(heights) - min(heights[6:30]) < 6 or max(-np.diff(widths)) > 8):
        raise ValueError(f'Incomplete thumbs-up press or abrupt handoff: {widths}')
    if len(accents) != len(samples):
        raise ValueError('Missing voice accent samples')
    return dict(accents=accents, round_max_step=round(max(steps), 2), thumb_peak_width=max(widths),
                thumb_peak_height=max(heights), thumb_end_width=widths[-1], thumb_max_drop=int(max(-np.diff(widths))))


def compare(video, reference):
    indexes = {value[0] for value in MARKS.values()}
    anchors = {i: image for i, image in enumerate(frames(reference, True)) if i in indexes}
    if set(anchors) != indexes:
        raise ValueError('Incomplete English reference')
    original = measure(reference, anchors, reference=True)
    if original['frames'] != 660:
        raise ValueError("Expected Marat's 660-frame English reference")
    actual = measure(video, anchors)
    delta = {key: n - original['first_visible'][key] for key, n in actual['first_visible'].items()}
    return dict(video=actual, reference=original, delta_frames=delta,
                motion=check_motion(video, actual['first_visible']),
                controls=live_controls(video, json.loads(video.with_suffix('.json').read_text())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference)))
