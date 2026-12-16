"""Detect ghost text during the Android greeting and away message exits.

Measure how much of the stationary reply remains once the messages
have slid away. Use the same video's own wallpaper and translated text.
"""

import cv2 as cv
import numpy as np

from upload_check import audit_review


def detail(frame):
    # Restrict the matched detail to the central part of the reply. The
    # animated sticker, input glass and outgoing message are outside it.
    channel = frame[952:1044, 184:610, 1].copy()
    return channel.astype('f') - cv.GaussianBlur(channel, (13, 13), 2.5)


def replies(images):
    wall = detail(images[265])
    ink = detail(images[236]) - wall
    energy = float(np.mean(ink * ink))
    if energy < 40:
        raise ValueError('Missing incoming reply before exit')
    # The reply starts sliding earlier in the light chat. From frame 245
    # the middle of both chats is clear of stationary letter shapes. A
    # crossfade over the moving content leaves a measurable ghost here.
    failed, residual = [], []
    for i in range(245, 256):
        sample = detail(images[i]) - wall
        fraction = float(np.mean(sample * ink)) / energy
        residual.append(fraction)
        if fraction > .14:
            failed.append(i)
    return dict(intervals=[[245, 255]], anchors=[236, 265], examined=len(residual),
                max_stationary_fraction=round(max(residual), 4), failed=failed)


if __name__ == '__main__':
    raise SystemExit(audit_review(('greeting_message', 'away_message'),
                                  (236, 265), replies, __doc__))
