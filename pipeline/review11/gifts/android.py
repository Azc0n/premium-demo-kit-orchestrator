"""Native pixel-paywall Papakha pass, plus the matching Jennifer collections take."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[3]
r9=ROOT/'pipeline/review9/droid13'
sys.path.insert(0,str(r9))
import render
def finish(dest):
    job=json.loads((r9/'manifest.json').read_text())['scenes']['gifts']
    job.pop('sha256',None)
    source=ROOT/'.local/review10/Android/gifts/out/gifts.android.en.cut.mov'
    taps=json.loads(source.with_name('gifts.android.en.taps.json').read_text())['taps']
    assert taps==[t for t in job['taps'] if t['t'] not in (7.733,12.2833,13.7663)]
    fresh=ROOT/".local/review11/Android/gifts/out/gifts.android.en.taps.json"
    assert json.loads(fresh.read_text())["taps"]==taps[:3]
    render.HERE=Path(__file__).resolve().parent
    render.finish(ROOT,'gifts',source,job,dest/'gifts.mp4')
if __name__=='__main__':finish(Path(sys.argv[1]).resolve())
