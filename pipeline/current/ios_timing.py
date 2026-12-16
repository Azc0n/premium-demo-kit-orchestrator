"""Select a continuous 60 Hz path through real simulator frames for short loops."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import cv2 as cv
import numpy as np
from functools import lru_cache


def select(take, normalize):
    src = take/'source'
    raw = str(src/'take.raw.mp4')
    base = np.array(json.loads((src/'mapping.json').read_text()))
    start = json.loads((src/'take.json').read_text())['frame0_take_seconds']
    t = (np.array(normalize.frame_times(raw))-start)*60
    # Keep the UI crop. The clock marker below it should not contribute to motion.
    preview = subprocess.check_output([normalize.FFMPEG,'-v','error','-fflags','+igndts','-threads','3','-i',raw,
        '-vf','crop=1206:1808:0:0,scale=156:234:flags=area,format=gray,setpts=N/(60*TB)','-fps_mode','passthrough',
        '-enc_time_base','1/6000','-f','rawvideo','-'])
    images = np.frombuffer(preview,np.uint8).reshape(-1,234,156)
    if len(images) != len(t):
        raise ValueError('Raw frame count does not match the presentation clock')

    @lru_cache(None)
    def motion(a,b):
        return cv.mean(cv.absdiff(images[a],images[b]))[0]

    n = len(base)
    step = np.array([motion(a,b) for a,b in zip(base,base[1:])])
    # Prefer steady increments in moving regions and allow native stills.
    typical = [0.] + [float(np.median(step[max(0,i-3):i+2])) for i in range(1,n)]
    # For a loop, the last encoded picture is the first again. The captured
    # cycle itself ends a frame later. Trim one still frame, away from a gesture.
    offset = 391 if take.name == 'ai_compose' else 179
    shift = np.zeros(n)
    if take.name!='gifts':
        shift[offset:] = 1.
    cases = []
    for i in range(n):
        if i in (0, n-1):
            reach = 2.1
        elif take.name == 'gifts':
            reach = 4.0 if 434 < i < 552 else 2.4
        else:
            reach = 3.65 if take.name=='infinite_reactions' or i>515 else 2.0
        k = np.flatnonzero(abs(t-i-shift[i])<=reach)
        cases.append(k if k.size else np.array([base[i]]))
    begin,end = min(((a,b) for a in cases[0] for b in cases[-1]),
        key=lambda ab: motion(*ab) + .018*(t[ab[0]]**2+(t[ab[1]]-n)**2))
    cases[0], cases[-1] = [begin], [end]
    costs = {begin:0.}
    pred = []
    for i,indices in enumerate(cases[1:],1):
        options = {}
        ref = typical[i]
        for j in indices:
            def energy(prev):
                v = motion(j,prev)
                ratio = (v+.14)/(ref+.14)
                # A large jump following a pause need not be a missing phase.
                pace = min(3.,abs(np.log(ratio)))**2 if ref>.13 else 0.
                hold = (500. if j==prev else 24.) * min(1.,ref*ref*5.) if v<.12*ref else 0.
                return costs[prev] + pace + hold + .12*(t[j]-t[prev]-1.)**2
            valid = [k for k in costs if k<=j]
            if not valid:
                continue
            k = min(valid,key=energy)
            options[j] = (float(energy(k)+.085*(t[j]-i-shift[i])**2),k)
        if not options:
            raise ValueError(f'Cannot sample slot {i}')
        pred.append({k:q[1] for k,q in options.items()})
        costs = {k:q[0] for k,q in options.items()}
    path = [end]
    for parent in reversed(pred):
        path.append(parent[path[-1]])
    path.reverse()
    print('frames',n,'start/end',begin,end,'seam',round(motion(begin,end),4),
          'max timing error (frames)',round(np.max(abs(t[path]-np.arange(n))),3), flush=True)
    for label,indices in [('base',base),('selected',path)]:
        values = [round(motion(a,b),3) for a,b in zip(indices,indices[1:])]
        print(label, 'possible holds', [i+1 for i in range(1,n-2)
              if min(values[i-1],values[i+1])>max(.55,values[i]*6)],
              'start',values[:6], 'end',values[-6:],flush=True)
    return list(map(int,path))


def render(project, directory, dest, mapping=None):
    os.environ['PATH'] = str(project/'pipeline/bin')+os.pathsep+os.environ['PATH']
    sys.path[:0] = [str(project/'pipeline/tools'),str(project/'pipeline/review5-ios/post')]
    import normalize
    import finish_clip
    cv.setNumThreads(1)
    source = directory/'source'
    raw = str(source/'take.raw.mp4')
    if mapping and mapping.exists():
        indices = json.loads(mapping.read_text())
    else:
        indices = select(directory, normalize)
        if mapping:
            mapping.write_text(json.dumps(indices)+'\n')
    if any(a>b for a,b in zip(indices,indices[1:])):
        raise ValueError('Non-monotonic selection')
    with tempfile.TemporaryDirectory() as tmp:
        movie = Path(tmp)/'take.mp4'
        count = normalize.encode(raw, normalize.probe(raw), indices, str(movie))
        if count!=len(indices):
            raise ValueError('Incomplete capture')
        args = finish_clip.build_parser().parse_args(['finish','--in',str(movie),'--out',str(dest),
            '--region','top','--taps',str(directory/'current-taps.json'),'--frames',str(count),
            '--preset','fast','--seam','force'])
        return args.func(args)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--mapping',type=Path)
    a=p.parse_args()
    sys.exit(render(a.project.resolve(),a.directory.resolve(),a.dest.resolve(),a.mapping))
