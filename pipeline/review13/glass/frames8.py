"""Keep live app compositing under the Android chat header during transcription."""
from pathlib import Path
import runpy
import sys
import numpy as np

VOICE = Path(__file__).resolve().parents[2] / 'review11/voice'
sys.path.insert(0, str(VOICE))
Base = runpy.run_path(str(VOICE / 'frames8.py'))['Frames']
from press import smooth, mix


class Frames(Base):
    def __call__(self, i, frame):
        if self.key == 'animated_emoji':
            import frog
            return frog.apply(self, i, frame)
        return super().__call__(i, frame)

    def surfaces(self, i, f):
        # Keep the 48dp ChatActivityFadeView transition, including the live
        # photo and sticker passing under the raised controls. Only the
        # status area needs protecting from the accelerated return scroll.
        live = f[:222].copy()
        super().surfaces(i, f)
        y = np.arange(222, dtype='f')[:, None]
        mix(f[:222], live, smooth((y - 65.) / 44.))
