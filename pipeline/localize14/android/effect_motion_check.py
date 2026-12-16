"""Measure a delivered Android Effects MP4 without importing the renderer."""
import cv2 as cv
import numpy as np


def glass_bands(frame, reference):
    # Compare the actual message contours on both sides of the cutout
    # at the scale of the glass. An opaque fill has zero local contrast.
    # Split before either convolution. A post-filter crop would spread
    # the opaque black bezel into the left and right comparison patches.
    sides = []
    for start in (142, 430):
        side = frame[:110, start:start+208]
        img = cv.resize(side.astype('f'), (52, 28), interpolation=cv.INTER_AREA)
        if reference:
            img = cv.GaussianBlur(img, (19, 19), 2.95)
        else:
            img = cv.GaussianBlur(img, (5, 5), .72)
        detail = img - cv.GaussianBlur(img, (41, 41), 7.)
        sides.append(detail[2:22, 7:-7])
    return np.hstack(sides)


def _shift(before, after):
    # Multiple columns remain legible through the live foreground effect.
    # Each independently votes for the signed list displacement.
    values = []
    for x in range(5, 560, 70):
        block = before[80:450, x:x+60]
        score = cv.matchTemplate(after[:, x:x+60], block, cv.TM_CCOEFF_NORMED)
        if score.max() > .55:
            values.append(80-int(score.argmax()))
    if not values:
        return 0, 0
    shift = int(round(np.median(values)))
    return shift, int(np.count_nonzero(abs(np.array(values)-shift) <= 1))


def date_ink(frame):
    """Locate the dark service-chip fill independently of the translated text."""
    # The old date was centred horizontally, but its height in the chat
    # depends on how many lines the greeting and reply occupy. Slide one
    # chip-height window over all possible positions in the conversation.
    b, g, r = frame[192:756, 295:485].astype('i2').transpose(2, 0, 1)
    service = ((g > 84) & (g < 148) & (g-r > 26) & (g-b > 6) & (b-r > -6))
    return int(np.convolve(service.sum(1), np.ones(43, dtype='i'), 'valid').max())


def picker(path):
    """Check the palette opening, swipe and uninterrupted same-day chat."""
    capture = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    steps, failed, minima, opening = [], [], [], []
    previous = None
    hearts = []
    chips = []
    try:
        for start, end in ((276, 319), (381, 424)):
            capture.set(cv.CAP_PROP_POS_FRAMES, start)
            for i in range(start, end+1):
                ok, frame = capture.read()
                if not ok:
                    raise ValueError(f'Incomplete Android effects picker at {i}')
                if start == 276:
                    paper = frame[164:654, 163:723].min(2)
                    cells = paper.reshape(7, 70, 8, 70)[:, 5:-5, :, 5:-5]
                    ink = (cells < 146).sum(axis=(1, 3))
                    # The neon spark is intentionally smaller than the
                    # other shapes, and the final row enters an edge fade.
                    if i < 288:
                        # The last row is still rising. The four fully
                        # exposed rows must already carry full-colour ink.
                        earlier = np.delete(ink[1:5].ravel(), 7)
                        opening.append(int(earlier.min()))
                        if earlier.min() < 104 or ink[1, 7] < 5:
                            failed.append(i)
                        continue
                    floor = np.full((7, 8), 120)
                    floor[1, 7] = 8
                    floor[-1] = 40
                    minima.append(ink)
                    if (ink < floor).any():
                        failed.append(i)
                else:
                    current = cv.cvtColor(frame[159:635, 165:725], cv.COLOR_BGR2GRAY)
                    if previous is not None:
                        dy, votes = _shift(previous, current)
                        steps.append(dy)
                        if votes < 3 or not 1 <= dy <= 26:
                            failed.append(i)
                    if 399 <= i <= 403:
                        # Once above the bubbles, the kissing face must have
                        # a whole red heart. Follow the measured displacement
                        # rather than assuming the nominal scroll curve.
                        y = 689 - sum(steps)
                        b, g, r = cv.split(frame[y:y+20, 699:722].astype('i2'))
                        count = int(((r>130) & (r-g>65) & (r-b>55)).sum())
                        hearts.append(count)
                        if count < 236:
                            failed.append(i)
                    previous = current
        # After the reply settles, before the round video rises, the
        # unwanted date is unobscured in every language. Even the narrowest
        # of the old chips contributes over 2,000 pixels in this interval.
        capture.set(cv.CAP_PROP_POS_FRAMES, 854)
        for i in range(854, 889):
            ok, frame = capture.read()
            if not ok:
                raise ValueError(f'Incomplete Android effects chat at {i}')
            chips.append(date_ink(frame))
            if chips[-1] > 700:
                failed.append(i)
    finally:
        capture.release()
    natural = (538 <= sum(steps) <= 544 and 18 <= max(steps) <= 26 and
               max(steps[:3]) <= 7 and max(steps[-5:]) <= 4 and
               max(abs(np.diff(steps))) <= 7)
    return dict(opening=[276, 287], opening_min_ink=opening,
                ready=[288, 319], min_ink=np.min(minima, axis=0).tolist(),
                swipe=[381, 424], steps=steps, signed_distance=sum(steps),
                kiss_ink=hearts, date_window=[854, 888], max_date_ink=max(chips),
                failed=failed, ok=bool(natural and not failed))
