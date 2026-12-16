"""Finish Android Review 13 directly from archived emulator takes (60 fps)."""
from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / '.local/create13/glass'
OUT = ROOT / '.local/create13/edits/Android'
sys.path.insert(0, str(ROOT / 'pipeline/review11/android'))
import build
from panels import DISTANCE, scroll, install_checklist

render = build.render


def install():
    build.install()
    install_checklist()
    grade = render.replay.grade
    adjust, targets = grade.adjust, grade.retarget

    def move_switch(key, taps):
        targets(key, taps)
        if key == 'last_seen':
            tap = taps['taps'][3]
            assert round(tap['t'] * 60) == 366
            tap['y'] -= DISTANCE * 402. / 780.

    def finish(edit, i, frame):
        if edit.key == 'translations':
            from history import translate
            return translate(edit, i, frame)
        result = adjust(edit, i, frame)
        if edit.key == 'last_seen':
            return scroll(edit, i, result)
        return result
    grade.adjust, grade.retarget = finish, move_switch


def register(out, key, scratch):
    name = 'Android/' + key + '.mp4'
    read = render.replay.read
    record = read(ROOT / 'pipeline/review12/review/touches.json')[name]
    taps = read(scratch / (key + '.touches.json'))['taps']
    if key == 'last_seen':
        record['taps'][3]['y'] -= DISTANCE
    assert len(taps) == len(record['taps'])
    for tap, loc in zip(taps, record['taps']):
        assert abs(tap['t'] * 60 - loc['frame']) <= .51
        assert all(abs(tap[dim] * 780 / 402 - loc[dim]) < 1. for dim in 'xy')
    if key == 'last_seen':
        record['sha256'] = render.replay.sha(out)
        (scratch / 'taps.json').write_text(json.dumps({name:record}, indent=2)+'\n')


if __name__ == '__main__':
    render.CLIPS = ('todo', 'last_seen', 'translations')
    render.SCRATCH, render.OUT = SCRATCH, OUT
    render.install_passes, render.register = install, register
    render.main()
