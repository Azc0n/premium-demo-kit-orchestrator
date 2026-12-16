"""Process the original English Android voice capture with live upper glass."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KEY = 'voice_to_text'


def build():
    code = ROOT / 'pipeline/review9/droid13'
    sys.path.insert(0, str(code))
    import render
    job = json.loads((code / 'manifest.json').read_text())['scenes'][KEY]
    source = ROOT / job['input']
    render.verify(source, job['sources'][job['input']])
    job.pop('sha256')
    render.HERE = HERE
    output = ROOT / '.local/create13/edits/Android' / (KEY + '.mp4')
    render.finish(ROOT, KEY, source, job, output)


if __name__ == '__main__':
    build()
