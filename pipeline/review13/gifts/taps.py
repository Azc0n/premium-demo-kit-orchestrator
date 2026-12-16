"""Store exact contact frames and the measured centres of the new target rows."""
from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parents[3]
out=root/'.local/create13'
old=json.loads((root/'pipeline/review12/review/touches.json').read_text())
def taps(path):return json.loads(path.read_text())['taps']
points={
    'Android/gifts.mp4':(4,taps(out/'gifts/aligned/gifts/out/gifts.android.en.taps.json')),
    'iOS/gifts.mp4':(4,taps(out/'gifts/ios/high2/taps.json')[4:6]),
    'Android/emoji_status.mp4':(4,taps(out/'status/avd/emoji_status/out/emoji_status.android.en.taps.json')[4:5]),
    'iOS/emoji_status.mp4':(4,[dict(x=201,y=470)])}
result={}
for name,(start,changes) in points.items():
    data=old[name]
    for i,t in enumerate(changes,start):
        data['taps'][i].update(x=round(t['x']*780/402),y=round(t['y']*780/402))
    path=out/'edits'/name
    if path.exists():data['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    result[name]=data
(out/'gifts/taps.json').write_text(json.dumps(result,indent=2)+'\n')
