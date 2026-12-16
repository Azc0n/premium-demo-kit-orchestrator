"""Build the AVD capture gate from contiguous, changing spans of approved English playback."""
import json,sys,os
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[3]
work=root/'.local/locale14'
# A disjoint source may be used for one or more ranges of the final film.
parts={'message_privacy':{'S':[(0,60),(211,390)],'C':[(91,180),(420,960)]},
       'last_seen':{'A':[(0,449)],'B':[(482,951)]},
       'message_privacy_legacy':{'A':[(0,380)]},'gifts':{'':[(0,1078)]}}
# Foreground overlays (3D motion, deliberate isolated material, spinning
# counters) are composited at 60 Hz after capture. Their motion alone does
# not prove that the native scene was moving before the overlay.
excl={'profile_badge':[(0,300)],'animated_emoji':[(63,124)],
      'voice_to_text':[(76,140),(543,610)],'no_ads':[(118,195)],
      'ai_compose':[(0,1200)],'peer_colors':[(60,200),(245,376)],
      'faster_download':[(0,234),(320,455)],'folder_tags':[(30,180)],
      'emoji_status':[(455,588)],'pm_noforwards':[(627,770)]}
def intervals(d,lo,hi):
    hot=(d>.235)
    hot[:lo]=False;hot[hi:]=False
    # Individual holds and focus changes are acceptable. A run of missing
    # surfaces during a continuous movement requires a fresh native take.
    win=13
    counts=np.convolve(hot.astype(int),np.ones(win,dtype=int),'same')
    steady=counts>=11
    indices=np.flatnonzero(steady)
    if not len(indices):return []
    groups=np.split(indices,np.where(np.diff(indices)>5)[0]+1)
    rows=[]
    for group in groups:
        i=max(lo,int(group[0])-4)
        j=min(hi,int(group[-1])+5)
        while j-i>=14:
            e=min(i+45,j) if j-i>=62 else j
            ratio=float(hot[i:e].mean())
            if ratio>=.8:
                rows.append([i,e,round(min(.96,max(.78,ratio-.04)),2)])
            i=e
    return rows
def build():
    out={}
    for p in sorted((work/'qc').glob('en-Android-*.npz')):
        key=p.stem.split('-')[-1]
        f=np.load(p)['frames'].astype('f')
        d=np.r_[0,np.abs(f[1:]-f[:-1]).mean((1,2))]
        for a,b in excl.get(key,[]):d[a:b]=0
        for part,ranges in parts.get(key,{'':[(0,len(d)-14)]}).items():
            raw=key+('.'+part if part else '')
            rows=[]
            for a,b in ranges:rows+=intervals(d,a,b)
            if rows:out[raw]=rows
    return out
def report(obj):
    for key,gates in obj.items():
        scene,_,part=key.partition('.')
        scores=[]
        for p in work.glob(f'android/takes/*/{scene}/out/{scene}.android.en{part}.picks.json'):
            arr=json.loads(p.read_text()).get('picks')
            if not arr:continue
            rates=[len(set(arr[i:j]))/(j-i) for i,j,q in gates]
            failures=sum(r+.001<g[2] for r,g in zip(rates,gates))
            scores.append(p.parents[2].name+':'+str(failures)+'/'+str(len(rates)))
        print(key,' '.join(scores) or len(gates))
if __name__=='__main__':
    rules=build();report(rules)
    if '--write' in sys.argv:
        dst=work/'android/gate.json'
        stage=dst.with_suffix('.new')
        stage.write_text(json.dumps(rules,indent=1)+'\n')
        stage.replace(dst)
