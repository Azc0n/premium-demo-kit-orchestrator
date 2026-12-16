"""Move the native layers of the two iOS reaction choosers in sync."""
import cv2 as cv
import numpy as np

# Travel of Charlotte's and Emma's text in 3x display pixels. UIKit sometimes
# holds its resting pose, then gives us two ticks of motion in one refresh.
FIRST = (0, 42, 71, 98, 134, 169, 231, 319, 421, 518, 601, 654, 696, 726, 741)
TAP = (7, 25, 52, 85, 125, 174, 239, 321, 416, 514, 596, 655, 696, 724, 742)
SECOND = (0, 7, 52, 83, 125, 208, 300, 401, 517, 618, 696, 749, 786, 814, 831, 848, 863)
DRAG = (4, 19, 45, 81, 135, 209, 300, 403, 515, 616, 693, 748, 786, 814, 834, 850, 863)


def picker(src, i, frame):
    if 121 <= i < 121 + len(FIRST):
        old, new = FIRST[i - 121], TAP[i - 121]
        top, icons, bottom, lift, fraction = 558, 626, 694, .137, .221
    elif 605 <= i < 605 + len(SECOND):
        old, new = SECOND[i - 605], DRAG[i - 605]
        top, icons, bottom, lift, fraction = 253, 340, 406, .0175, .283
    else:
        return frame

    # Move each emoji row and the whole context menu rigidly. Use only
    # the unused vertical space within the picker to adjust its height.
    def anchors(d):
        center = icons + round(fraction * d)
        edge = top - round(lift * d)
        return [182, edge, edge + 10, center - 49, center + 49,
                bottom + d - 10, bottom + d, len(frame) + d]

    y = np.interp(np.arange(182, len(frame)), anchors(new), anchors(old)).astype('f')
    x = np.arange(frame.shape[1], dtype='f')
    xx, yy = np.meshgrid(x, y)
    image = frame
    if old > new:
        # Pull the remaining part of the 'Delete' row from the complete
        # recording below the output crop. Never stretch the last scanline.
        tail = src.frame((0, len(frame), frame.shape[1], old - new + 3), i)
        image = np.vstack((frame, tail))
    frame[182:] = cv.remap(image, xx, yy, cv.INTER_CUBIC)
    return frame
