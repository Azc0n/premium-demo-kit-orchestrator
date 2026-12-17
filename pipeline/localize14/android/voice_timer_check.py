"""The recording timer must only fade once the voice message has been sent.

The timer is drawn on the clip clock, while the input below it is the take. If
the send starts late in a take, the drawn digits are gone before the recorded
ones, and the clock lights up again for a frame or more. Measures the darkest
ink of the timer against the paper of the input. Frame numbers start from zero.
"""
import numpy as np

from upload_check import audit_review

TIMER = np.s_[1085:1130, 95:285]
WINDOW = (394, 401)
NOISE = 8.                      # the crossing hint and the codec stay below this


def contrast(frame):
    ink = frame[TIMER].min(2).astype('f')
    return float(np.median(ink)-np.percentile(ink, .5))


def timer(images):
    values = [contrast(images[i]) for i in range(WINDOW[0], WINDOW[1]+1)]
    failed = [WINDOW[0]+k for k in range(1, len(values)) if values[k] > min(values[:k])+NOISE]
    # A window without any timer at the start proves nothing.
    if values[0] < 90.:
        failed.insert(0, WINDOW[0])
    return dict(intervals=[list(WINDOW)], examined=len(values), contrast=[round(v, 1) for v in values], failed=failed)


if __name__ == '__main__':
    raise SystemExit(audit_review('voice_to_text', WINDOW, timer, __doc__))
