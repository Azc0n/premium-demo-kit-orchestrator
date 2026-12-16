"""Re-run the native Android export using the appearance take and gift statuses."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'pipeline/review9/droid13'
sys.path.insert(0,str(BASE))
import render


def taps(take):
    src=take/'gifts.android.en.taps.json'
    return json.loads(src.read_text())['taps']


def shots():
    main=ROOT/'.local/review10/Android/gifts/out'
    first=ROOT/'.local/review11/Android/gifts/out'
    profile=ROOT/'.local/create12/gifts/Android/gifts/out'
    scene=json.loads((BASE/'manifest.json').read_text())['scenes']['gifts']
    scene.pop('sha256',None)
    # Appearance begins seven seconds later in the complete reel. Both
    # gestures must still contact the same tiles on the same display ticks.
    replay=taps(first)+[dict(t,t=round(t['t']+7.,3)) for t in taps(profile)]
    assert taps(main)==replay==[t for t in scene['taps'] if t['t'] not in (7.733,12.2833,13.7663)]
    return main/'gifts.android.en.cut.mov',scene


if __name__=='__main__':
    source,scene=shots()
    render.HERE=Path(__file__).resolve().parent
    render.finish(ROOT,'gifts',source,scene,Path(sys.argv[1]).resolve()/'gifts.mp4')
