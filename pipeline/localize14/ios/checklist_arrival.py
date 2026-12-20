"""Measure the English checklist and paperclip on the same display ticks."""
import av
import cv2 as cv
import numpy as np


# Marat’s generated EN/iOS clip, measured at 720 px wide. Keep just the
# landmarks here so a local render does not need the reference movie.
ENGLISH = dict(
    sheet=dict(start=242, midpoint=244, end=248, paperclip=252),
    card=dict(first=241, title=245, footer=250, settled=252, last_step_px=4,
              top_offsets_px=[600, 544, 515, 438, 357, 282, 226, 157, 98, 43, 4, 0]))


def sheet_close(frames):
    """Track the light left edge above the composer, away from the new bubble."""
    tops, landed, focused, distances = [], [], [], []
    # Match the final paperclip at its resting size and position. A large
    # blurred icon passing across the checklist is still in flight.
    clip = frames[276][1001:1059, 19:77]
    first = 235
    for i in range(first, 271):
        image = frames[i]
        strip = image[215:985, 10:189]
        light = cv.inRange(strip, (206, 176, 206), (255, 255, 255))
        # The dimmed incoming bubble (gray 211) can touch the sheet at
        # the top. Below the chat midpoint the glass is already translucent.
        light[:375] = cv.inRange(strip[:375], (214, 214, 214), (255, 255, 255))
        light = cv.morphologyEx(light, cv.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        stats = cv.connectedComponentsWithStats(light)[2][1:]
        # The sheet extends to the bottom of the strip. A bright avatar
        # can enter the top of the strip after the paperclip has returned.
        y = max((row for row in stats if row[4] > 140 and row[1] + row[3] == light.shape[0]),
                key=lambda row: row[4], default=None)
        tops.append(215 + int(y[1]) if y is not None else 985)
        match = cv.matchTemplate(image[988:1072, :99], clip, cv.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv.minMaxLoc(match)
        distances.append(float(np.hypot(x - 19, y - 13)))
        # A recognisable icon may still be moving or sharpening. Keep the
        # original visibility landmark for old reference comparisons, and
        # use the fully focused icon to compare actual stops at 1 px.
        landed.append(score >= .85 and distances[-1] <= 8)
        focused.append(score >= .99 and distances[-1] <= 1)
    if max(tops[:4]) > 225 or min(tops[-4:]) < 970 or not all(landed[-4:]):
        raise ValueError('Missing open checklist or final paperclip')
    start, middle, end = [first + int(np.flatnonzero(np.asarray(tops) >= 215 + 770 * p)[0])
                          for p in (.05, .5, .95)]
    rest = first + next(i for i in range(len(landed)) if all(landed[i:]))
    settled = next((first+i for i in range(len(focused)-2) if all(focused[i:])), None)
    if not start < middle < end <= rest:
        raise ValueError('The checklist did not collapse gradually into the paperclip')
    # Include the onset before the 5% crossing and stop at the stable icon.
    steps = np.diff(tops[:rest-first+1])
    return dict(start=start, midpoint=middle, end=end, paperclip=rest, paperclip_settled=settled,
                top_y_from_235=tops,
                travel_frames=end-start, to_clip_frames=rest-start,
                max_landing_error_px=round(max(distances[rest-first:]), 2),
                peak_step_px=int(np.abs(steps).max()),
                peak_step_change_px=int(np.abs(np.diff(steps)).max()))


def card_arrival(frames):
    """Track the sent card behind the sheet, in pixels below its resting position."""
    still = cv.cvtColor(frames[276], cv.COLOR_BGR2GRAY)
    window = {i: cv.cvtColor(frames[i], cv.COLOR_BGR2GRAY) for i in range(238, 271)}

    def track(x, y, w, h, threshold):
        tile = still[y:y+h, x:x+w]
        offsets = {}
        for i, frame in window.items():
            match = cv.matchTemplate(frame[y-8:, x:x+w], tile, cv.TM_CCOEFF_NORMED)
            _, score, _, (_, dy) = cv.minMaxLoc(match)
            if score >= threshold:
                offsets[i] = dy - 8
        if not offsets:
            raise ValueError(f'Missing checklist detail at ({x}, {y})')
        return offsets

    # The right corner clears the sheet before the title. Require all four
    # details to agree at rest, since the composer can obscure the bottom.
    top = track(669, 350, 23, 47, .65)
    title = track(235, 386, 217, 39, .92)
    footer = track(358, 895, 201, 36, .92)
    bottom = track(540, 958, 124, 22, .95)
    moving = [i for i in window if any(abs(row.get(i, 999)) > 1
                                      for row in (top, title, footer, bottom))]
    rest = max(moving, default=237) + 1
    if (rest > 267 or not min(top) < min(title) < min(footer) <= rest
            or min(title) > rest - 2 or any(i not in top for i in range(min(top), rest))):
        raise ValueError('Missing progressive reveal or stable checklist')
    if any(i not in title or abs(title[i] - top.get(i, 999)) > 4
           for i in range(min(title), rest + 1)):
        raise ValueError('Checklist title detached from its top edge')
    return dict(first=min(top), title=min(title), footer=min(footer), settled=rest,
                last_step_px=abs(title[rest-1] - title[rest]),
                previous_step_px=abs(title[rest-2] - title[rest-1]),
                top_offsets_px=[top[i] for i in range(min(top), rest + 1)])


def joint_motion(actual):
    """Compare the two moving surfaces throughout the handoff.

    The list moves by one English checklist (about 600 px). The sheet
    moves and scales while its bounds change from 720x955 to a square.
    Its top edge is therefore quadratic in the shared animation progress.
    """
    sheet, card = actual['sheet'], actual['card']
    top = np.asarray(sheet['top_y_from_235'])
    offsets = np.asarray(card['top_offsets_px'])
    def crossing(samples, threshold, start):
        indices = np.flatnonzero(samples >= threshold)
        if not len(indices):
            raise ValueError('Incomplete sheet or list motion')
        return start + int(indices[0])

    # In the 720x1080 crop the open sheet begins at y=125. Its centre
    # moves from y=602.5 to 1030 as its width falls from 720 to 74 px.
    differences = []
    for fraction in (.25, .50, .75):
        center = 602.5 + (1030 - 602.5) * fraction
        height = (955 - 235 * fraction) * (1 - (1 - 74 / 720) * fraction)
        edge = crossing(top, center - height / 2, 235)
        message = crossing(600 - offsets, 600 * fraction, card['first'])
        differences.append(edge - message)
    steps = -np.diff(offsets)
    peak = int(steps.max())
    if sheet['paperclip_settled'] is None:
        raise ValueError('Paperclip still moving or blurred after the send')
    gap = sheet['paperclip_settled'] - card['settled']
    # The title can remain behind the glass for the first few frames.
    # Require progressive disclosure, overlapping travel and a gentle stop.
    if not (240 <= card['first'] <= 247 and 257 <= card['settled'] <= 266
            and 10 <= sheet['travel_frames'] <= 19 and 15 <= len(offsets) - 1 <= 25):
        raise ValueError(f"Unexpected send duration: sheet {sheet['travel_frames']}, "
                         f"card {card['first']}–{card['settled']}")
    if max(map(abs, differences)) > 2 or abs(gap) > 2:
        raise ValueError(f'Glass and chat out of phase: {differences}, landing {gap}')
    if sheet['peak_step_px'] > 170 or peak > 85 or steps.min() < -1:
        raise ValueError(f"Jump during coordinated send: sheet {sheet['peak_step_px']}, card {peak}")
    if card['last_step_px'] > 9 or np.max(steps[-3:]) > 23:
        raise ValueError('Abrupt stop at the end of the send')
    return dict(phase_gaps_frames=differences, paperclip_minus_card_frames=gap,
                peak_card_step_px=peak)


def check_arrival(actual, original):
    """Compare on the 60 Hz clock, without phase alignment or retiming."""
    offsets = {key: actual[group][key] - original[group][key]
               for group, keys in [('sheet', ('start', 'midpoint', 'end', 'paperclip')),
                                   ('card', ('first', 'title', 'footer', 'settled'))]
               for key in keys}
    card = actual['card']
    gap = actual['sheet']['paperclip'] - card['settled']
    last = card['last_step_px']
    problems = []
    if any(abs(delta) > 1 for delta in offsets.values()):
        problems.append(f'timing outside ±1 frame: {offsets}')
    if abs(gap) > 1:
        problems.append(f'paperclip and card settle {gap} frames apart')
    # Compare every moving corner to the adjacent reference ticks. The
    # first sample may be partly occluded, so only test shared interior ticks.
    ref = original['card']
    path = ref['top_offsets_px']
    for i, position in enumerate(card['top_offsets_px'], card['first']):
        j = i - ref['first']
        if 0 < j < len(path) - 1 and not path[j+1] - 4 <= position <= path[j-1] + 4:
            problems.append(f'card outside ±1 frame at f{i}: {position} px from rest')
            break
    # A skipped display update can stay inside the position envelope
    # but still move the card twice as far as its neighbours.
    steps = -np.diff(card['top_offsets_px'])
    if np.min(steps) < -1 or np.max(steps) > 1.25 * np.max(-np.diff(path)):
        problems.append('checklist reversed or jumped during arrival')
    # Marat eases from ~40 to 4 px at 720-wide resolution. Leave room for
    # sampling and rounding but reject a full-speed jump to zero.
    if last > ref['last_step_px'] + 8 or last * 2 > card['previous_step_px']:
        problems.append(f'abrupt final card step: {last} px')
    if problems:
        raise ValueError(', '.join(problems))
    return dict(delta_frames=offsets, paperclip_minus_card_frames=gap)


def inspect_export(path):
    """Read only the send interval of an already verified 720 x 1080 export."""
    frames = {}
    with av.open(str(path)) as movie:
        movie.seek(235 * av.time_base // 60)
        for frame in movie.decode(video=0):
            i = round(frame.pts * frame.time_base * 60)
            if 235 <= i <= 270 or i == 276:
                frames[i] = frame.to_ndarray(format='bgr24')
            if i >= 276:
                break
    if len(frames) != 37:
        raise ValueError('Missing checklist arrival frames')
    actual = dict(sheet=sheet_close(frames), card=card_arrival(frames))
    actual['comparison'] = joint_motion(actual)
    return actual
