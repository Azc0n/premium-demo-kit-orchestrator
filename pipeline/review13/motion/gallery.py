"""Open native Photos and Gallery directly from the wallpaper command."""
from functools import lru_cache
import json
import sys

import cv2 as cv
import numpy as np


# Only the former preset-button tap disappears. The press on the photograph
# now precedes the first frame of its preview on both platforms.
PICK = {'iOS': 238, 'Android': 218}


def update(contacts, platform, field):
    index = 3 if platform == 'iOS' else 2
    del contacts[index]
    contacts[index][field] = PICK[platform] if field == 'frame' else PICK[platform]/60.


def contacts(pipe, platform):
    data = json.loads((pipe / 'review12/review/touches.json').read_text())
    taps = data[platform+'/wallpapers.mp4']['taps']
    update(taps, platform, 'frame')
    return taps


def ease(t):
    v = min(1., max(0., t))
    return v*v*(3.-2.*v)


def descent(t):
    u = min(1., max(0., t))
    return (1.-u)**3.7*(1.+2.7*u)


def lift_photos(back, sheet, i):
    # The native modal has a 71 pt top inset. Anchor the dimmed navigation
    # and system controls to the device, translate only the modal itself.
    delay = i-157
    p = descent(delay/21.)
    y = round(214.+1595.*p)
    amount = ease((delay-9.)/10.)
    out = cv.convertScaleAbs(back, alpha=1.-.31*ease((delay-4.)/12.))
    out[:214] = cv.addWeighted(out[:214], 1.-amount, sheet[:214], amount, 0.)
    if i >= 170:
        out[64:130] = sheet[64:130]
    region = out[y:]
    coming = sheet[214:214+len(region)]
    region[165:] = coming[165:]
    # Use the native continuous corners. Under the exposed material the
    # chat continues to move independently while the profile closes.
    part = coming[:165]
    yy, xx = np.ogrid[:len(part), :1206]
    edge = np.minimum(xx, 1205-xx)
    corner = ((yy < 34) & (edge < 147)) | ((yy < 155) & (edge < 39))
    mask = np.clip((part.min(2).astype('f')-196.)/37., 0., 1.)
    mask[~corner] = 1.
    cv.blendLinear(part, region[:len(part)], mask, 1.-mask, region[:len(part)])
    return out


def photos(pipe, work):
    sys.path.insert(0, str(pipe / 'review9/ios17'))
    from replay import JOBS, check
    from sheet import profile_floor, missed_refresh
    name = 'wallpapers'
    archive = pipe.parent / '.local/review9/ios17'
    job = JOBS[name]
    for rel, digest in job['inputs'].items():
        check(archive / rel, digest)
    sys.argv = ['render.py', name, job['batch'], job['cut'], '--output', str(work / 'iOS')]
    from render import Cut, engine
    from papers import leave_profile
    schedule = engine.tap_schedule

    def touch(tap, *args, **kwargs):
        states = schedule(tap, *args, **kwargs)
        n = tap.frame
        if n == PICK['iOS']:
            # A fixed grid makes the old two-refresh minimum visible.
            # Contract the ring until contact, then let it go immediately.
            states[n-1] = tuple(.5*(x+y) for x, y in zip(states[n-2], states[n]))
        return states

    engine.tap_schedule = touch

    class Photos(Cut):
        def setup(self):
            super().setup()
            update(self.taps['taps'], 'iOS', 't')
            self.metadata['touches'] = [dict(t, frame=round(t['t']*60)) for t in self.taps['taps']]

        def image(self, i, f):
            if i == 103:
                extra = archive / 'takes/plain35/wallpapers/source/take.mp4'
                return engine.VideoSource(str(extra)).frame(self.crop, i)
            if i == 157:
                return leave_profile(self, i, missed_refresh(self, f))
            return super().image(i, f)

        @lru_cache(1)
        def sheet(self):
            return super().hook(self.src, self.geo, 276, self.still(276).copy())

        def hook(self, src, geo, i, f):
            self.geo = geo
            pick = PICK['iOS']
            if 158 <= i < 178:
                backing = super().hook(src, geo, i, f)
                return lift_photos(profile_floor(self.still, i, backing), self.sheet(), i)
            if 178 <= i <= pick:
                return self.sheet().copy()
            if pick < i < 310:
                # Carry every original refresh of the preview, and let the
                # photo read before the night control receives its own tap.
                if i == pick+1:
                    self.preview = src.frames(geo.crop, 279, 31)
                j = min(309, i-pick+278)
                if i <= pick+31:
                    self.day = super().hook(src, geo, j, next(self.preview))
                return self.day.copy()
            return profile_floor(self.still, i, super().hook(src, geo, i, f))

    Photos(name, job['batch'], 'review13').finish()


def lift_gallery(edit, i, f):
    import r8walls as native
    # The native gallery media, toolbar, and controls are one surface. Keep
    # the status area in device coordinates through the entire sheet lift.
    native.tint_header(edit, f)
    sheet = native.gallery(edit)
    p = descent((i-95.)/29.)
    y = round(1170.*p)
    out = cv.convertScaleAbs(f, alpha=1.-.11*(1.-p))
    status = cv.addWeighted(out[:84], p, sheet[:84], 1.-p, 0.)
    out[y:] = sheet[:1170-y]
    out[y:min(y+84, 1170)] = sheet[84:85]
    out[:84] = status
    return out


def gallery(pipe, work):
    sys.path.insert(0, str(pipe / 'review10/android'))
    import render
    replay = render.replay
    project = pipe.parent / '.local/current'
    replay.configure(project)
    render.install_passes()
    import r8walls as native

    original = replay.grade.adjust
    retarget = replay.grade.retarget

    def target(key, taps):
        retarget(key, taps)
        update(taps['taps'], 'Android', 't')

    def scene(edit, i, frame):
        pick = PICK['Android']
        if 96 <= i < 124:
            return lift_gallery(edit, i, frame)
        if 124 <= i <= pick:
            return native.gallery(edit).copy()
        if pick < i < 298:
            return native.present(edit, min(295, i-pick+281))
        return original(edit, i, frame)

    replay.grade.retarget = target
    replay.grade.adjust = scene
    name = 'wallpapers'
    job = replay.read(pipe / 'review9/droid/jobs.json')[name]
    batch = pipe.parent / '.local/review8/droid/bench' / job['batch']
    for rel, digest in job['source_files'].items():
        if replay.sha(batch / rel) != digest:
            raise ValueError(f'Changed source {batch/rel}')
    dest = work / 'Android'
    replay.render(batch, name, dest / 'wallpapers.mp4', dest, project)
