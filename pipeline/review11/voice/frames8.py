"""Replace the previous finishing hook for the voice-to-text AVD take."""
from pathlib import Path
import sys

import numpy as np

from press import ROOT, Press, smooth, mix

sys.path.insert(0, str(ROOT / 'pipeline/review9/droid13'))
from android_render import Edit
from record9 import EXIT
import phase8
import voice8


class Frames(Edit):
    def prepare(self):
        self.after = self.still(598)
        self.press = Press(self.after, False)
        self.before = self.still(538)
        self.plain = self.after[966:1062, 344:460].copy()
        self.plain[10:70] = self.press.paper
        # Keep the curved lower leading corner of the outgoing bubble.
        y, x = np.ogrid[966:1062, 344:460]
        mask = np.clip(31.-np.hypot(np.minimum(x-362., 0.), np.maximum(y-1016., 0.)), 0., 1.)
        mix(self.plain[10:70], self.after[976:1036, 344:460], 1. - mask[10:70])

    def reaction(self, i, f):
        if i == 539:
            self.prepare()
        if i in (539, 540):
            # Hold the full last line until the native transcription mask opens.
            y = 965 - (i - 539)
            f[y:y+42, 348:652] = self.before[965:1007, 348:652]
            return
        if i < 557:
            off = (42, 38, 31, 25, 20, 16, 12, 9, 7, 5, 3, 2, 1, 0, 0, 0)[i-541]
            f[966+off:1062, 344:460] = self.plain[off:]
        if i == 615:
            # The original voice message is now occluded by the title.
            header = f[145:221, 322:461].copy()
        self.press.show(f, i, EXIT[i-600] if i >= 600 else 0)
        if i == 615:
            mix(f[145:221, 322:461], header, 1. - smooth((np.arange(145, 221)[:, None] - 200.) / 13.))

    def surfaces(self, i, f):
        # The original AVD slide leaves a ghost of the previous message in
        # the status bar and under the field. Both clear regions are in this
        # take. Leave the live header, active typing and recording untouched.
        if i == 0:
            self.top = self.still(620)[:222].copy()
            # Restore the native wallpaper between the time and status icons.
            # Keep dark status ink for contrast with the light gradient.
            self.top[32:67, 46:138] = f[32:67, 46:138]
            self.top[32:67, 660:750] = f[32:67, 660:750]
            y, x = np.ogrid[:222, :780]
            d = np.minimum(np.minimum(np.abs(x-56.), np.abs(x-724.)),
                           np.maximum(np.abs(x-389.5) - 233., 0.))
            buttons = smooth((46. - np.hypot(d, y - 154.9)) / 2.)
            self.safe = smooth((213. - y) / 34.) * (1. - buttons)
            self.composer = self.still(0)[1040:].copy()
        mix(f[:222], self.top, self.safe)
        if 56 <= i < 79 or 218 <= i < 249 or 599 <= i < 633:
            # Keep the optical material of the empty composer and let the
            # native history emerge out of the space behind the floating bar.
            y = np.arange(1040, 1170)[:, None]
            a, b = ((56, 79) if i < 79 else (218, 249) if i < 249 else (599, 633))
            amount = smooth((i - a) / 5.) * smooth((b - i) / 6.)
            mix(f[1040:], self.composer, amount * smooth((y - 1044.) / 28.))

    def __call__(self, i, frame):
        frame = phase8.apply(self, i, frame)
        # Use the same Android capture timing corrections and transcription
        # cue. The previous static thumb and separate SUPER layer are omitted.
        out = voice8.status(self, frame, ink=12.)
        if i <= 174:
            voice8.recording(self, i, out)
        if 198 <= i <= 205:
            voice8.transcript(self, i, out)
        if 300 <= i <= 310:
            voice8.record_timer(self, i, out)
        if 76 <= i <= 138:
            voice8.button(self, i, out)
        if 311 <= i <= 398:
            voice8.record9.timer(self, i, out)
        if 396 <= i <= 615:
            voice8.record9.duration(self, i, out)
        if 539 <= i <= 615:
            self.reaction(i, out)
        self.surfaces(i, out)
        return out
