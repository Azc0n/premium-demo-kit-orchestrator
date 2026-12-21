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
    'hint_back': (101, (212, 357, 320, 420), 42),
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
            # The rotating →A only presents its reverse side briefly.
            hold = 1 if name == 'hint_back' else 3
            runs[name] = runs[name] + 1 if score > .63 else 0
            if runs[name] == hold:
                found[name] = i - hold + 1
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


def spin_masks(path, first, last):
    """Isolate violet ink above the first button, excluding the moving duck."""
    masks = []
    with av.open(str(path)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if i >= last:
                break
            if i < first:
                continue
            rgb = cv.resize(frame.to_ndarray(format='rgb24'), (720, 1080), interpolation=cv.INTER_AREA)
            r, g, b = cv.split(rgb[660:886, 376:718].astype(np.float32))
            ink = np.clip((b-r-6)/32, 0, 1) * np.clip((b-g-18)/14, 0, 1)
            masks.append(cv.GaussianBlur(cv.resize(ink, (171, 113)), (3, 3), .7))
    return np.array(masks)


def compare_spin(video, reference, offset):
    # Match the entire turn with ONE shift. Aligning each frame separately
    # would hide a dropped pose, especially when the symbol turns edge-on.
    poses = spin_masks(reference, 84, 127)
    window = spin_masks(video, 84 + offset - 4, 127 + offset + 4)
    if len(window) != len(poses) + 8:
        raise ValueError('Incomplete 3D hint')
    def overlap(candidate):
        union = np.maximum(poses, candidate).sum(axis=(1, 2))
        return np.minimum(poses, candidate).sum(axis=(1, 2)) / np.maximum(union, 1)
    scores = np.stack([overlap(window[k:k+len(poses)]) for k in range(9)])
    best = int(scores.mean(axis=1).argmax())
    if scores[best].min() < .55:
        raise ValueError(f'Check the rotating hint near reference frame {84 + scores[best].argmin()}')
    return dict(frames=len(poses), offset=offset + best - 4,
                median_overlap=round(float(np.median(scores[best])), 3))


def check_motion(video, marks):
    """Track the open round video and the single yellow thumb in the English layout."""
    steps, widths = [], []
    previous = None
    with av.open(str(video)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if marks['round_video'] + 16 <= i < marks['video_text'] - 15:
                # Inside the circle, away from its controls and the tap indicator.
                face = frame.to_ndarray(format='gray')[610:835, 120:342]
                if previous is not None:
                    steps.append(float(cv.absdiff(face, previous).mean()))
                previous = face
            age = i - marks['thumb_and_avatar']
            if age >= 60:
                break
            if age >= 0:
                rgb = frame.to_ndarray(format='rgb24')[879:982, 280:354]
                r, g, b = cv.split(rgb.astype(np.int16))
                yellow = (r > 207) & (g > 114) & (r - b > 93) & (r - g < 121)
                blobs = cv.connectedComponentsWithStats(yellow.astype(np.uint8))[2][1:]
                widths.append(max((int(w) for x, y, w, h, area in blobs if area > 30), default=0))
    if not steps or max(steps) > 18:
        raise ValueError(f'Round video restarted during transcription: {max(steps, default=None)}')
    if len(widths) != 60 or max(widths) < 33 or not 14 <= widths[-1] <= 25 or max(-np.diff(widths)) > 8:
        raise ValueError(f'Incomplete thumbs-up press or abrupt handoff: {widths}')
    return dict(round_max_step=round(max(steps), 2), thumb_peak_width=max(widths),
                thumb_end_width=widths[-1], thumb_max_drop=int(max(-np.diff(widths))))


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
                spin=compare_spin(video, reference, delta['hint_back']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference)))
