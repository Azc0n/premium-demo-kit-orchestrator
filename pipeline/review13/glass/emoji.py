"""Finish the 6x Froggo AVD take with its original 60 Hz interaction cues."""
from pathlib import Path
import json
import sys
from prepare import KEY, ROOT, SHOT


def export():
    sys.path.insert(0, str(ROOT / 'pipeline/review9/droid13'))
    import render
    job = json.loads((render.HERE / 'manifest.json').read_text())['scenes'][KEY]
    job.pop('sha256')
    source = SHOT / 'out' / (KEY + '.android.en.cut.mov')
    events = json.loads(source.with_name(KEY + '.android.en.taps.json').read_text())['taps']
    for tap in events:
        tap['y'] -= 271
    assert job['taps'] == events
    render.HERE = Path(__file__).resolve().parent
    dest = ROOT / '.local/create13/edits/Android' / (KEY + '.mp4')
    render.finish(ROOT, KEY, source, job, dest)


if __name__ == '__main__':
    export()
