"""Verify the leading reaction in each Android compact and expanded menu."""
import cv2 as cv
import numpy as np


class FirstCheck:
    # Once a slot reaches its full width the left edge is shared by both
    # directions. Follow the icon vertically as the panel clears the camera.
    windows = ((46, 153), (512, 651))

    def __init__(self):
        self.samples = {}

    def update(self, i, image):
        if not any(start <= i <= end for start, end in self.windows):
            return
        b,g,r = cv.split(image[207:359,37:114].astype('i2'))
        yellow = (r-b > 89) & (r > 167) & (g > 93)
        # The duck has an orange beak. A left-shifted thumb or a pale
        # loading thumbnail is not proof that the previous pick is there.
        bill = (r-g > 113) & (r > 163) & (b < 128)
        self.samples[i] = int(yellow.sum()), int(bill.sum())

    def report(self):
        failed = []
        minimum = []
        for index, (start, end) in enumerate(self.windows):
            rows = []
            for tick in range(start, end+1):
                yellow,bill = self.samples.get(tick, (0,0))
                if yellow < (900 if not index else 735) or index and bill < 70:
                    failed.append(tick)
                rows.append((yellow,bill))
            minimum.append([min(parts) for parts in zip(*rows)])
        return dict(status='inspect' if failed else 'ok', failed=failed,
                    intervals=self.windows, minimumYellow=[p[0] for p in minimum],
                    minimumBeak=minimum[1][1])
