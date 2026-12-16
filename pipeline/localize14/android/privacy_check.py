"""Check the Android Last Seen profile-to-chat slide for duplicated messages.

The check is independent of AVD source files. It follows the visible part
of the entering page and tests the pale-green outgoing bubble, including
the narrow second strip that can appear below it for a single exposure.
"""
import cv2 as cv
import numpy as np

from privacy_slide import CHAT
from upload_check import audit_review


def privacy(images):
    # The hand sticker above and the dog's cream highlights below the
    # message can also be very light. Only inspect the message corridor.
    # Use the moving left edge to exclude the outgoing profile.
    first = 683
    last = first + len(CHAT) - 1
    duplicate, incomplete, heights = [], [], []
    for i, left in enumerate(CHAT, first):
        b, g, r = cv.split(images[i][570:769, left+2:775])
        paper = (g > 228) & (b > 179) & (r > 199) & (cv.subtract(g, b) > 13)
        rows = np.flatnonzero(paper.sum(1) > 12)
        runs = np.split(rows, np.flatnonzero(np.diff(rows) > 6) + 1)
        bands = [int(v[-1] - v[0] + 1) for v in runs if len(v) >= 2]
        if len(bands) > 1:
            duplicate.append(i)
        # During entry, only a few pixels of the rounded leading corner
        # are visible. From 689 all locales show a full-height section.
        if i >= 689:
            height = max(bands, default=0)
            heights.append(height)
    # Use the language's own settled height. Wrapped captions can be
    # taller. A narrow duplicate at the old crop line is never valid.
    settled = heights[-1]
    for i, height in enumerate(heights, 689):
        if settled < 60 or abs(height - settled) > 4:
            incomplete.append(i)
    return dict(intervals=[[first, last]], examined=len(CHAT), duplicate=duplicate,
                incomplete=incomplete, height_px=[min(heights), max(heights)],
                failed=sorted(set(duplicate + incomplete)))


if __name__ == '__main__':
    raise SystemExit(audit_review('last_seen', (683, 683 + len(CHAT) - 1), privacy, __doc__))
