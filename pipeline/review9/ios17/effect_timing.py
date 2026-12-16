"""Restore motion across the two pauses while the native menus are prepared."""
from motion import Midpoints, between


class Effects(Midpoints):
    # In the original simulator timing map, phase 233 appears four times
    # when opening the picker. The falling balloons advance by exactly one
    # step after that pause. Delay the start of the effect by three ticks
    # during the quiet menu hold, keeping every native phase in order.
    # Ease the sticker preview into Send over its last six ticks.
    steps = {111, 124, 137, 588, 589, 590}
    skips = {267, 268, 269, 592, 593, 594}

    def frames(self, crop, start, count):
        stop = start + count
        # Single-frame lookups are source references for other compositors.
        if start or stop < 595:
            yield from super().frames(crop, start, count)
            return
        previous = None
        for n, frame in enumerate(super().frames(crop, start, count)):
            if n in self.skips:
                continue
            if n in self.steps:
                yield between(previous, frame)
            previous = frame.copy() if n + 1 in self.steps else None
            yield frame
