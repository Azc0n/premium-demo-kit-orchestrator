"""Track the Android checklist bubble through five successive confirmations."""
import numpy as np
from upload_check import audit_review

FIRST = (326, 341)
STARTS = tuple(range(326, 447, 30))
WINDOW = (STARTS[0], STARTS[-1] + 20)
MAX_SPEED_CHANGE = 7


def top(image):
    # The preceding message can be as wide as the checklist. Find the gap
    # exposing the wallpaper and follow the card immediately below it. The
    # median across the interior excludes the rounded corners and avatar.
    level = np.median(image[300:456, 170:695].min(2), axis=1)
    edges = np.flatnonzero((level[:-4] < 188) & (level[1:-3] < 200)
                           & (level[2:-2] >= 200) & (level[3:-1] > 213)
                           & (level[4:] > 213))
    if not len(edges):
        raise ValueError('Missing checklist edge')
    return 302 + int(edges[-1])


def first_confirmation(images):
    first, last = FIRST
    rows = [top(images[i]) for i in range(first, last + 1)]
    step = np.diff(rows)
    change = np.abs(np.diff(step))
    failed = set((first + 1 + np.flatnonzero(change > MAX_SPEED_CHANGE)).tolist())
    failed.update((first + 1 + np.flatnonzero(step > 1)).tolist())
    # Wrapped text in a service row increases travel by one line. In either
    # layout the response must start from rest and visibly move the card.
    travel = rows[0] - rows[-1]
    if max(rows[:4]) - min(rows[:4]) > 1 or not 48 <= travel <= 90:
        failed.add(first)
    return dict(intervals=[list(FIRST)], examined=len(rows), failed=sorted(failed),
                top_px=rows, step_px=step.tolist(), travel_px=travel,
                max_speed_change_px=int(change.max()), limit_px=MAX_SPEED_CHANGE)


def bottom(image):
    # The title eventually moves under the toolbar. The lower edge stays
    # visible above the service notices for the entire sequence. Export
    # noise moves the antialiased last row of the card across 219, so a
    # resting card read 866/868 px in Persian. 212 keeps that row inside.
    width = (image[408:1046, ::3].min(2) > 212).sum(1)
    span = np.flatnonzero((width[:-2] > 130) & (width[1:-1] > 130) & (width[2:] > 130))
    if not len(span):
        raise ValueError('Missing lower checklist edge')
    return 410 + int(span[-1])


def motion(images):
    initial = first_confirmation(images)
    failed = set(initial['failed'])
    steps = []
    intervals = []
    for start in STARTS:
        stop = start + 20
        intervals.append([start, stop])
        rows = [bottom(images[i]) for i in range(start, stop + 1)]
        travel = rows[0] - rows[-1]
        # A one-line notice shifts the list by 58–59 px. An extra
        # translated line makes that 90–91 px. Compare the same fraction
        # of each trip, keeping the independent 7 px test on the first tap.
        if not 54 <= travel <= 96 or max(rows[:4]) - min(rows[:4]) > 1:
            failed.add(start)
        speed = np.diff(rows)
        change = np.abs(np.diff(speed))
        failed.update((start + 1 + np.flatnonzero(speed > 1)).tolist())
        failed.update((start + 1 + np.flatnonzero(change > .13 * travel)).tolist())
        steps.append(dict(start=start, bottom_px=rows, travel_px=travel,
                          max_speed_change_px=int(change.max()),
                          peak_frame=start + 1 + int(change.argmax())))
    return dict(intervals=intervals, examined=sum(b-a+1 for a, b in intervals),
                failed=sorted(failed), first=initial, steps=steps, relative_limit=.13)


if __name__ == '__main__':
    raise SystemExit(audit_review('todo', WINDOW, motion, __doc__))
