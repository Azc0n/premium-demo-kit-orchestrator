"""Drive the studio star poses between the two live Telegram badges."""
import json
from math import pi, sin
from pathlib import Path
import re
import runpy

import cv2 as cv

ROOT = Path(__file__).resolve().parents[3]
STUDIO = ROOT/'pipeline/review9/studio'
POSES = ROOT/'.local/review9/studio/star'


def arm(script):
    """The catalog contains just the two taps. Sample each badge before it moves."""
    row = script['start']['peer']
    beats = script['beats']
    taps = [i for i, b in enumerate(beats) if b['action'] == 'tap']
    if [beats[i].get('target') for i in taps] != ['nav.back', 'chatList.row:' + row]:
        raise ValueError('Expected a return to the list and the same Premium contact')
    for kind, index in zip(('push', 'pop'), reversed(taps)):
        if kind == 'push':
            # Release on the next display tick. The row opens a new chat
            # controller before the navigation curve can begin.
            beats[index]['hold'] = 1/60
        beats.insert(index, dict(action='command', name='starFlight', hidden=True,
                                 params=dict(kind=kind, row=row, dir='badge-poses', track='badge-track.json')))


def arc(t):
    return sin(pi * min(1., max(0., t))) ** 2


def appearance(way, n, ease):
    """The two independent envelopes from review11/badge/render.py Join."""
    if n < 12:
        return 1 - ease(n / 5.5), 1 - ease(n / 8)
    if way:
        return ease((n - 35) / 13), ease((n - 28) / 16)
    return ease((n - 34) / 17), ease((n - 30) / 17)


def studio_track():
    """Use the centre exposure for each real-time pose, with the original iOS path."""
    flight = runpy.run_path(str(STUDIO/'flight8.py'))
    cx, cy, height = json.loads((POSES/'box.json').read_text())
    rotations = {item['name']: item['yaw'] for item in json.loads((POSES/'poses.json').read_text())}
    track = dict(artWidth=780, starFill=height/832, starCenter=[cx/832, cy/832])
    for way, kind in enumerate(('pop', 'push')):
        frames = []
        for n in range(flight['N'][way] + 1):
            pose, p, q, lift = flight['motion'](way, n)
            # The studio arcs bend the header anchor during travel. Apply
            # that displacement only in proportion to its current weight.
            bend = 106 * arc((n-3)/37) if way else 42 * arc(n/12)
            dx = bend * (q if way else 1-q) + (25 if way else -24) * lift
            dy = 100 * arc((n-1)/34) * p if way else 0
            name = f'{way}_{n}_1.png'
            if not (POSES/name).is_file():
                raise FileNotFoundError(POSES/name)
            if abs(rotations[Path(name).stem] - pose['yaw']) > 1e-6:
                raise ValueError(f'Unexpected star orientation at {name}')
            # Match the studio pivot correction as the star turns edge-on.
            # The two original endpoint icons measure 26 and 28 art pixels.
            rise = (243 if way else 286) * lift
            scale = (26 + 2 * (1 - p if way else p) + rise) / height
            alpha = cv.imread(str(POSES/name), cv.IMREAD_UNCHANGED)[:, :, 3]
            m = cv.moments(alpha)
            dx -= .54 * lift * (m['m10']/m['m00'] - cx + .5) * scale
            dy -= .47 * lift * (m['m01']/m['m00'] - cy + .5) * scale
            flat, tone = appearance(way, n, flight['ease'])
            frames.append(dict(n=n, x=q, y=p, dx=dx, dy=dy, h=rise, flat=flat, tone=tone,
                               yaw=pose['yaw'], file=name))
        track[kind] = dict(start=dict(x=0, y=0, h=1), end=dict(x=1, y=1, h=1), frames=frames)
    return track


def stage(dst):
    track = studio_track()
    (dst/'badge-track.json').write_text(json.dumps(track, indent=2))
    link = dst/'badge-poses'
    if not link.exists():
        link.symlink_to(POSES, target_is_directory=True)
    return track


def verify(log, plan):
    """A completed navigation alone does not demonstrate the Premium badge."""
    cues = plan['checks']['badgeFlights']
    if not plan['warmup'] or [b['cue']['id'] for b in plan['beats'] if b.get('name') == 'starFlight'] != cues:
        raise ValueError('Missing badge rehearsal or flight cues')
    if 'warmup starFlight: joined native header and row' not in log.splitlines():
        raise ValueError('Missing native Premium badge artwork during rehearsal')
    expected = [('pop', 59), ('push', 52)]
    counts = [str(n) for _, n in expected]
    for prefix, mode in [('warmup ', 'prepared'), ('', 'cached')]:
        lines = [line[len(prefix):] for line in log.splitlines() if line.startswith(prefix + 'starFlight: ')]
        receipts = '\n'.join(lines)
        poses = re.findall(r'^starFlight: (pop|push) ' + mode + r' (\d+) poses$', receipts, re.M)
        start = 'frame 0' if prefix else 'scheduled'
        starts = re.findall(r'^starFlight: ' + start + r' at \+(\d+) ms, (\d+) frames, source (.+), target (.+)$',
                            receipts, re.M)
        done = re.findall(r'^starFlight: done \((\d+) frames\)$', receipts, re.M)
        if ([(kind, int(n)) for kind, n in poses] != expected or
                [s[1] for s in starts] != counts or done != counts):
            raise ValueError(f'Incomplete {mode} badge flights')
    if len(cues) != 2 or starts[0][2] != starts[1][3] or starts[1][2] != starts[0][3]:
        raise ValueError('Badge flights did not return to the same header and list row')
    return [dict(cue=cue, frames=int(n), scheduled_delay_ms=int(delay), source=source, target=target)
            for cue, (delay, n, source, target) in zip(cues, starts)]
