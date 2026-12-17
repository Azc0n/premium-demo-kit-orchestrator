"""Shared timing for the two native wallpaper captures, in 60 Hz frames.

Keyframes identify actions, not a resampling rule. Each renderer keeps
native gestures at display speed and adds time when the UI has settled.
"""
from bisect import bisect_left

RAW_FRAMES = 870
OUTPUT_FRAMES = 1050
# The Pixel take records the rest between the finished card and the reaction.
REST_AT = 11.5
REST_FRAMES = 33
PIXEL_FRAMES = RAW_FRAMES + REST_FRAMES
CLOCK = {
    'iOS': {
        0: 0, 50: 50, 92: 107, 149: 168,
        180: 225, 206: 285, 232: 345, 266: 405,
        337: 477, 579: 725, 605: 751, 674: 820,
        677: 857, 839: 1019, 869: 1049,
    },
    'Android': {
        0: 0, 42: 65, 94: 139,
        140: 225, 178: 285, 216: 345, 281: 405,
        341: 477, 601: 740, 604: 751, 681: 828,
        724: 871, 872: 1019, 902: 1049,
    },
}


def at(platform, source_index):
    """Locate a review window between two events on the presentation clock."""
    events = CLOCK[platform]
    if source_index in events:
        return events[source_index]
    count = PIXEL_FRAMES if platform == 'Android' else RAW_FRAMES
    if source_index == count:
        return OUTPUT_FRAMES
    if not 0 <= source_index < count:
        raise ValueError(source_index)
    keys = list(events)
    i = bisect_left(keys, source_index)
    a, b = keys[i-1], keys[i]
    return events[a] + round((source_index-a) * (events[b]-events[a]) / (b-a))
