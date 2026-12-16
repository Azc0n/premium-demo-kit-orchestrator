"""Check the closing shortcut picker against the same clip's settled photo.

Adjacent strips of one photograph should agree on its vertical translation.
A torn photo has two individually convincing matches at different offsets.
The reference comes from the same language so text reflow can change the
photo's height in the chat. All frame numbers are zero-based.
"""

import cv2 as cv
import numpy as np

from upload_check import audit_review


def photo(images):
    reference = images[479][:, 185:650:2, 1].copy()
    spans, samples, failed = [], [], []
    for i in range(455, 463):
        frame = images[i][:, 185:650:2, 1].copy()
        # The preceding message exits separately at the beginning. Omit
        # its upper text line and the lower edge of the composer glass.
        top = 740 if i == 455 else 660
        matched = []
        for y in range(top, 1013, 12):
            strip = frame[y:y+24]
            if strip.std() < 20:
                continue
            search = reference[212:min(y+26, 1007)]
            corr = cv.matchTemplate(search, strip, cv.TM_CCOEFF_NORMED)[:, 0]
            best = int(corr.argmax())
            if corr[best] >= .95:
                matched.append((y, y - 212 - best))

        # Do not compare different messages across a blank section. The
        # native opening spring allows a few pixels of local deformation.
        jumps = [abs(d1 - d0) for (a, d0), (b, d1) in zip(matched, matched[1:])
                 if b - a <= 48]
        spans.append(max(jumps, default=0))
        samples.append(len(matched))
        if spans[-1] > 6 or samples[-1] < 8:
            failed.append(i)

    return dict(intervals=[[455, 462]], anchors=[479], examined=len(spans),
                max_step_px=max(spans), steps_px=spans,
                matched_strips=samples, failed=failed)


if __name__ == '__main__':
    raise SystemExit(audit_review('quick_replies', (455, 479), photo, __doc__))
