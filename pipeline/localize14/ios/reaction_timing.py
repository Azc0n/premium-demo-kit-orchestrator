"""Select real iOS presentations of the reaction and the chat scroll."""
import os
import subprocess

import cv2 as cv
import numpy as np

from adjacent import luminance



def _frames(file, first, last):
    # Decode the presentation window once at the same downscaled ratio
    # as the stripe sampler. Keep the software path for batch hosts.
    if os.getenv('IOS_SOFTWARE') != '1':
        vf = (f"select='between(n,{first},{last})',scale_vt=w=192:h=416:color_matrix=bt709,"
              "hwdownload,format=nv12,crop=192:288:0:0,scale=180:270:flags=area,format=gray,settb=1/60,setpts=N")
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-threads', '1',
               '-hwaccel', 'videotoolbox', '-hwaccel_output_format', 'videotoolbox_vld',
               '-i', str(file), '-an', '-filter_threads', '1', '-vf', vf, '-enc_time_base', '1:60',
               '-fps_mode', 'passthrough', '-pix_fmt', 'gray', '-frames:v', str(last-first+1),
               '-f', 'rawvideo', '-threads', '1', '-']
        run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if run.returncode == 0 and len(run.stdout) == (last-first+1)*180*270:
            return np.frombuffer(run.stdout, np.uint8).reshape(-1, 270, 180).astype('i2')
    return luminance(file, first, last, bottom=False)


def _displacement(a, b):
    # Ignore the header and composer. A separate TGS can keep changing
    # even when no new list position has been presented.
    a = a[61:245].astype('u1')
    b = b[61:245].astype('u1')
    p = cv.goodFeaturesToTrack(a, 190, .008, 5)
    if p is None:
        return 0.
    q, valid, _ = cv.calcOpticalFlowPyrLK(a, b, p, None, winSize=(23, 23), maxLevel=2)
    d = q - p
    votes = d[(np.abs(d[..., 0]) < 1.25) & (valid > 0), 1]
    return float(-np.median(votes)) * 780 / 180 if len(votes) else 0.


def _span(images, lo, hi, count):
    """Place the adjacent low-motion poses between two locked presentations."""
    delta = np.abs(np.diff(images[lo:hi+1], axis=0)).mean((1, 2))
    if hi-lo >= count:
        # Extra refreshes of a stationary sticker can hide intermediate
        # phases. Use distinct exposures, preserving order and both ends.
        changes = np.flatnonzero(delta >= .14)+1
        if len(changes) < count:
            changes = np.sort(np.argsort(-delta, kind='stable')[:count]+1)
        elif len(changes) > count:
            changes = changes[np.rint(np.linspace(0,len(changes)-1,count)).astype(int)]
        changes[-1] = hi-lo
        return [lo]+(lo+changes).tolist()
    # A shorter source can only be held on its least active exposures.
    distance = np.r_[0., np.cumsum(.02 + np.minimum(.42, delta))]
    nominal = np.interp(np.linspace(0., distance[-1], count+1), distance,
                        np.arange(len(distance)))
    path = np.rint(nominal).astype(int)
    return (lo + path).tolist()


def _flight(images, plan):
    changes = np.abs(np.diff(images[plan[328]:plan[358]+1], axis=0)).mean((1, 2))
    sweep = np.flatnonzero(changes > 5.) + plan[328] + 1
    if len(sweep) < 6:
        return
    # A high-rate burst of identical pressed poses can consume the first
    # moving slot. Match actual poses backward from the drawer's release.
    head = int(sweep[0])
    poses = [head]
    for index in range(head-1, plan[311], -1):
        if np.mean(np.abs(images[poses[-1]] - images[index])) > .23:
            poses.append(index)
        if len(poses) == 11:
            break
    if len(poses) < 11:
        return
    poses.reverse()
    for index in range(head+1, int(sweep[-1])+1):
        if np.mean(np.abs(images[poses[-1]] - images[index])) > .23:
            poses.append(index)
    stop = 330 + len(poses) - 1
    if poses[-1] >= plan[378] or stop > 355:
        return
    plan[311:331] = _span(images, plan[311], poses[0], 19)
    plan[330:stop+1] = poses
    plan[stop:379] = _span(images, poses[-1], plan[378], 378-stop)


def _scroll(images, plan):
    first, last = plan[396], plan[497]
    cuts = np.abs(np.diff(images[first:last+1], axis=0)).mean((1, 2))
    active = []
    for j in np.flatnonzero(cuts > 1.):
        current = first+int(j)+1
        if _displacement(images[current-1], images[current]) > 1.49:
            active.append(current)
    if len(active) not in (34, 35):
        print('Native reaction scroll needs a retake:', len(active), flush=True)
        return
    # Use every actual position once. Keep the low-speed lead and tail
    # on either side of the 35-step sweep; do not synthesize a position.
    start = 444 if len(active) == 35 else 445
    if (plan[start:479] == active and plan[start-1] == active[0]-1):
        return
    previous = active[0] - 1
    plan[396:start] = _span(images, plan[396], previous, start-397)
    plan[start:479] = active
    plan[478:523] = _span(images, active[-1], plan[522], 44)


def _moving_phases(images, plan, left, right):
    """Keep each real pose in the flight, moving empty slots into the idle lead.

    A VFR callback can carry the previous screen. Decode the original
    presentation range, including surplus callbacks on either side. Avoid
    holding the middle of a flight just because its timestamp was nearest.
    """
    old = np.array(plan[left:right+1])
    before = np.abs(np.diff(images[old], axis=0)).mean((1, 2))
    moving = np.convolve((before > .8).astype(int), np.ones(7), 'same')
    if not np.any((before < .14) & (moving >= 2)):
        return
    first, last = old[0], old[-1]
    raw = np.abs(np.diff(images[first:last+1], axis=0)).mean((1, 2))
    indices = np.flatnonzero(raw >= .14)
    if len(indices) < 12:
        return
    count = right - left
    if len(indices) > count:
        # Keep the strongest delivery phases. Remove only low-contrast
        # intermediate refreshes, breaking ties in favour of the time map.
        distance = np.min(abs((indices+first+1)[:, None]-old),axis=1)
        ranking = np.minimum(raw[indices],.9)-.024*np.minimum(distance,8)
        indices = np.sort(indices[np.argsort(-ranking,kind='stable')[:count]])
    phase = np.r_[first,first+indices+1]
    phase[-1] = last
    if len(phase) <= count:
        # Ordered assignment of the idle slots. Penalise a stop surrounded
        # by motion on both sides much more than drift of one or two slots.
        hold = count+1-len(phase)
        energy = np.r_[0.,raw[indices],0.]
        slow = np.minimum(np.maximum(energy[:-1],energy[1:]),4.)
        depth = np.clip(np.convolve(slow,np.ones(5)/5,'same'),0,3)
        cost = slow + .8*depth
        times = np.ones(len(phase),dtype=int)
        for _ in range(hold):
            curr = np.repeat(phase,times)
            drift = abs(curr[np.minimum(np.arange(count+1),len(curr)-1)]-old)
            delay = np.r_[curr[0],curr][np.minimum(np.arange(count+1),len(curr))]
            penalty = np.cumsum((np.abs(delay-old)-drift)[::-1])[::-1]
            j = np.argmin(cost+4.*(times-1)+.018*penalty[np.cumsum(times)])
            times[j] += 1
        phase = np.repeat(phase,times)
    after = np.abs(np.diff(images[phase], axis=0)).mean((1, 2))
    def loss(d):
        return np.sum((d<.14)*np.convolve(np.minimum(d,4.),np.ones(7),'same'))
    if loss(after)+.1 < loss(before) and after.max() <= max(5.,before.max()*1.22):
        plan[left:right+1] = phase.tolist()


def select(file, mapping):
    """Return an ordered map into the unmodified take. No image generation."""
    first = mapping[121]
    images = _frames(file, first, mapping[827])
    plan = [slot-first for slot in mapping]
    _flight(images, plan)
    _scroll(images, plan)
    for a,b in ((121,175),(350,394),(399,437),(735,827)):
        _moving_phases(images,plan,a,b)
    assert all(x <= y for x, y in zip(plan, plan[1:]))
    return [index+first for index in plan]
