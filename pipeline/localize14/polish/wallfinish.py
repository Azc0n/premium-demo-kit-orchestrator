"""Validate the actual iOS message geometry before using its native tail."""
import re


def check_reply(root):
    # Compare positions, not arrival order in the JSON. The history sorts
    # by message timestamp after the wallpaper finishes uploading.
    geometry = next((s for s in (root/'autopilot.log').read_text().splitlines()
                     if s.startswith('geometry at12.4:')), '')
    rows = {int(key): int(y) for key, y in re.findall(r'msg(\d+)=-?\d+,(-?\d+),', geometry)}
    if not (1003 in rows and 1000000 in rows and 1900000 in rows
            and rows[1003] < rows[1000000] < rows[1900000]):
        raise ValueError(('Record the wallpaper confirmation before the reply', root, rows))
