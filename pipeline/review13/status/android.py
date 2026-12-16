"""Use the native popup's own tap and capture as a timed insert."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=ROOT/'pipeline/review9/droid13'
sys.path.insert(0,str(BASE))
import render
if __name__=='__main__':
    scene=json.loads((BASE/'manifest.json').read_text())['scenes']['emoji_status']
    scene.pop('sha256',None)
    taps=json.loads((ROOT/'.local/create13/status/avd/emoji_status/out/emoji_status.android.en.taps.json').read_text())['taps']
    assert len(taps)==5
    scene['taps'][4]['y']=taps[4]['y']
    render.HERE=HERE
    render.finish(ROOT,'emoji_status',ROOT/scene['input'],scene,Path(sys.argv[1]).resolve()/'emoji_status.mp4')
