"""Native and editorial clocks for the localized wallpaper walkthrough."""
from pathlib import Path
import sys

# The capture worker also runs as a standalone script from ios/.
base = str(Path(__file__).resolve().parents[1])
if base not in sys.path:
    sys.path.append(base)
from wall_clock import CLOCK, OUTPUT_FRAMES, RAW_FRAMES

CUES = CLOCK['iOS']
READING = (CUES[677] - CUES[674]) - (677 - 674)
TAPS = (50, 92, 149, 180, 206, 232, 266, 337, 579)


def assign_taps(taps):
    """Use the normal single-finger approach and release on all nine taps."""
    if len(taps) != len(TAPS) or any(t['kind'] != 'tap' for t in taps):
        raise ValueError('Unexpected wallpaper tap sequence')
    for tap, cue in zip(taps, TAPS):
        tap['t'] = CUES[cue] / 60.


def lead(frame):
    """Allow the profile and the context menu to rest after each spring."""
    source = frame
    previous = 0
    for anchor, still in ((92, 90), (149, 142)):
        extra = CUES[anchor] - anchor - previous
        if source <= still:
            break
        source = max(still, source - extra)
        previous += extra
    return source


def preview(frame):
    """Extend the idle preview, keeping both slider gestures at native speed."""
    source = frame - (CUES[337] - 337)
    # The capture reserves the end of this interval for a live sticker
    # and the confirmation in chat. Use the settled lock before the tap.
    extra = (CUES[579] - 579) - (CUES[337] - 337)
    if source > 537:
        source = max(537, source - extra)
    return source
