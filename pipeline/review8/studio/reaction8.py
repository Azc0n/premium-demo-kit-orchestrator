"""Move the native layers of the two iOS reaction choosers in sync."""
import cv2 as cv
import numpy as np

# Travel of Charlotte's and Emma's text in 3x display pixels. UIKit sometimes
# holds its resting pose, then gives us two ticks of motion in one refresh.
FIRST = (0, 49, 74, 100, 144, 176, 260, 348, 460, 561, 613, 669, 697, 727, 742)
TAP = (8, 27, 55, 92, 138, 193, 264, 352, 451, 543, 615, 665, 701, 726, 745)
SECOND = (6, 50, 79, 127, 209, 303, 405, 522, 621, 694, 743, 781, 814, 837, 849, 854, 864)
DRAG = (13, 39, 78, 134, 209, 302, 409, 519, 616, 691, 745, 784, 812, 832, 846, 857, 866)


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
