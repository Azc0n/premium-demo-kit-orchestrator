"""Recover native motion phases lost when a VFR capture crosses a slot boundary."""
import cv2 as cv
import numpy as np


def open_contact(mapping):
    # A contact page slides in, uninterrupted, after the tap on Teleport.
    # Each native position must be consumed once through the moving part.
    # Only use a spare in the same transition, keeping both ends locked.
    result = list(mapping)
    for i in range(366, 381):
        if result[i] != result[i-1]:
            continue
        j = next((j for j in range(i+1, 387) if result[j] > result[j-1]+1), None)
        if j is None or result[j-1]-result[i] != j-1-i:
            continue
        result[i:j] = range(result[i]+1, result[j-1]+2)
    return result


def luminance(path, first, last, *, bottom):
    """Decode just a short interval. Index by sorted PTS like the stripe sampler."""
    import av
    views = []
    with av.open(str(path)) as reader:
        stream = reader.streams.video[0]
        stream.thread_count = 2
        pts = sorted(p.pts for p in reader.demux(stream) if p.pts is not None)
        reader.seek(pts[first], stream=stream)
        for frame in reader.decode(stream):
            if frame.pts < pts[first]:
                continue
            plane = frame.planes[0]
            pixels = np.frombuffer(plane, 'u1').reshape(frame.height, plane.line_size)[:, :frame.width]
            height = round(frame.width * 1.5)
            crop = pixels[-height:] if bottom else pixels[:height]
            views.append(cv.resize(crop, (180, 270), interpolation=cv.INTER_AREA))
            if frame.pts >= pts[last]:
                break
    if len(views) != last-first+1:
        raise ValueError('Missing native exposures in ' + str(path))
    return np.stack(views).astype('i2')


def checklist_exit(path, mapping):
    # A spare presentation during the checklist dismissal is useful only
    # if it splits a real display hold into two similar non-zero steps.
    result = list(mapping)
    first, last = mapping[542], mapping[551]
    if last-first <= 9:
        return result
    views = luminance(path, first, last, bottom=False)
    for i in range(543, 551):
        left, current, right = result[i-1:i+2]
        if right-left <= 2:
            continue
        group = views[left-first:right-first+1]
        leading = np.abs(group-group[0]).mean((1, 2))
        trailing = np.abs(group-group[-1]).mean((1, 2))
        score = np.minimum(leading, trailing)
        best = int(score.argmax())
        if score[current-left] < .49 and score[best] > max(.8, .75*max(leading[best], trailing[best])):
            result[i] = left+best
    return result


def whale_poses(views, indices):
    # The native TGS has 53 advances across 57 display ticks. The four
    # longer poses are part of the sticker. Count backwards from the last
    # visible pose, just before the reset, so no gesture boundary moves.
    steps = np.abs(np.diff(views[:, 45:121, 20:108], axis=0)).mean((1, 2))
    poses = np.r_[0, np.cumsum(steps > .75)]
    advances = ~np.isin(np.arange(300, 357), (303, 317, 330, 344))
    wanted = poses[-1] - int(advances.sum()) + np.r_[0, np.cumsum(advances)]
    chosen = []
    for index, phase in zip(indices, wanted):
        start = max(index-2, chosen[-1]+1 if chosen else 0)
        candidates = np.flatnonzero(poses[start:index+3] == phase) + start
        if not len(candidates):
            return indices
        chosen.append(int(candidates[np.abs(candidates-index).argmin()]))
    return chosen


def upload(path, mapping):
    first = mapping[298]+1
    last = mapping[356]
    if last-first < 57:
        return mapping
    indices = np.array(mapping[299:357])-first
    views = luminance(path, first, last, bottom=True)
    chosen = whale_poses(views, indices)
    result = list(mapping)
    result[299:357] = [first+int(v) for v in chosen]
    return result


def profile_push(path, mapping):
    """Keep all first 15 phases of the native push, before the read-time tap."""
    first, stop = mapping[685], 734
    views = luminance(path, first, mapping[stop], bottom=False)
    # In the profile the upper-left area contains the portrait. The plain
    # strip of wallpaper at the leading edge of the chat crosses x=90 on
    # frame 698 in the 180 px preview. A slow capture can add a display
    # phase before that point. Keep the phase and use one less idle tick.
    tile = views[5, 51:105]
    observed = (tile.std(axis=0) < 12) & (tile.mean(axis=0) > 139)
    edge = int(np.flatnonzero(np.r_[observed, True])[0])
    if not 55 <= edge <= 117:
        raise ValueError(('Cannot register the chat slide', edge))
    start = 693 if edge > 89 else 694
    count = 15
    head = start+count-1
    result = list(mapping)
    result[686:start] = [first]*(start-686)
    result[start:start+count] = range(first+1, first+count+1)
    # Join the old time map after the sheet settles. Along the way select
    # distinct exposures of the two still-playing stickers. Favor a falling
    # change in luminance as the spring decelerates, then natural TGS steps.
    limit = mapping[stop]-first
    options = {count: (0., [])}
    for i in range(head+1, stop+1):
        states = {}
        expected = max(1.24, 5.5*.82**(i-709))
        for prev, (cost, steps) in options.items():
            for index in range(prev+1, min(limit, prev+4)+1):
                if not stop-i <= limit-index <= 4*(stop-i):
                    continue
                change = np.abs(views[prev]-views[index]).mean()
                score = cost + np.log(max(.01,change)/expected)**2
                score += .0025*(index+first-mapping[i])**2 + .016*(index-prev-1)**2
                if index not in states or states[index][0] > score:
                    states[index] = (score, steps+[index])
        options = states
    if limit not in options:
        raise ValueError('Not enough native phases in the chat transition')
    result[head+1:stop+1] = [index+first for index in options[limit][1]]
    return result


def reaction_flight(mapping):
    # The spring starts just after the short press. Use each presentation
    # from that take in order when the encoder bunched the still frames
    # before lift-off into the same clock slot, then repeated a flying pose.
    chosen = list(mapping)
    for i in range(337, 345):
        if chosen[i] != chosen[i-1]:
            continue
        for j in range(i-1, 334, -1):
            if chosen[j] > chosen[j-1]+1:
                for k in range(j, i):
                    chosen[k] -= 1
                break
    return chosen


def opening_positions(images, tags):
    """Locate the leading edge by matching each clip's own settled title."""
    if tags:
        strips = images[:, 52:240].transpose((0, 2, 1))
        pad, height = 0, 40
    else:
        strips = images[:, :, 20:-20]
        pad, height = 45, 37
    template = strips[-1, pad:pad+height].astype('f')
    positions = []
    for frame in strips:
        error = cv.matchTemplate(frame.astype('f'), template, cv.TM_SQDIFF_NORMED)[:, 0]
        best = int(error.argmin())
        positions.append(best - pad if error[best] < .011 else -1)
    return np.array(positions)


def opening_phase(images, mapping, tags):
    # The first pickup is sometimes sampled twice as densely as the
    # settled sheet. The middle position arrives 2–3 frames too early.
    # Match the original 180x270 capture geometry, using only frames
    # of this take. Keep the pause before the tap and the next action.
    pos = opening_positions(images, tags)
    mid, edge, threshold = (69, 80, 30) if tags else (71, 115, 43)
    lifted = np.abs(np.diff(images[mapping[59:68]], axis=0)).mean((1, 2))
    start = 60 + int(np.argmax(lifted > 1.65))
    if not 0 < pos[mapping[mid]] <= edge-threshold or (tags and start == 60):
        # The push can start on the very first sampled step. Only shift
        # a measured early crossing with a settled tail. Keep each moving
        # presentation, taking the extra slots from the pause at the end.
        if tags:
            candidate = min(range(64, 74), key=lambda i: abs(pos[mapping[i]]-edge))
            if (candidate in (65, 66, 67) and abs(pos[mapping[candidate]]-edge) < 19
                    and pos[mapping[candidate-1]] > pos[mapping[candidate]] > pos[mapping[candidate+1]] >= 0
                    and all(pos[mapping[i]] == 0 for i in range(88, 94))):
                delay = mid-candidate
                result = list(mapping)
                result[60:93] = [mapping[59]]*delay + list(mapping[60:93-delay])
                return result
        return mapping
    if not 61 <= start <= 64:
        return mapping
    delay = 3 if tags and start == 61 else 2
    end = 93
    chosen = list(mapping)
    chosen[start:start+delay] = [mapping[start-1]] * delay
    chosen[start+delay:end] = mapping[start:end-delay]
    # Where there are spare presentations, match the decelerating
    # native spring without stalling or reversing a pose.
    target = ([122, 99, 80, 65, 52, 41, 32, 24, 17, 12, 10] if tags else
              [175, 150, 115, 87, 65, 48, 35, 25, 19, 13, 10])
    for i, ideal in enumerate(target, mid-2):
        candidates = [j for j in range(max(chosen[i-1]+1,chosen[i]-1),
                                      min(chosen[i+1],chosen[i]+2)) if pos[j] >= 0]
        if candidates:
            chosen[i] = min(candidates, key=lambda j: abs(pos[j]-ideal))
    if not tags:
        # Half-speed sheets offer two native poses per output frame.
        # Avoid taking one pose then three near the maximum velocity.
        if chosen[mid]-chosen[start+delay] == 2*(mid-start-delay)-1:
            for i in range(mid-1, start+delay, -1):
                chosen[i] = chosen[i+1]-2
        for i in range(mid-1, start+delay, -1):
            if chosen[i+1]-chosen[i-1] == 4:
                chosen[i] = chosen[i+1]-2
    if abs(pos[chosen[mid]]-edge) > (10 if tags else 15):
        return mapping
    return chosen


def opening(path, mapping, tags):
    first = mapping[59]
    images = luminance(path, first, mapping[104], bottom=False)
    local = [i-first for i in mapping[:105]]
    selected = opening_phase(images, local, tags)
    return [int(i+first) for i in selected] + list(mapping[105:])


def available_steps(source, name, mapping):
    """Use spare display presentations when the stripe merged adjacent poses."""
    result = list(mapping)
    if name == 'infinite_reactions':
        # In both picker lifts the VFR boundary can absorb a presentation
        # of the pressed state and hold the sheet a frame later. Consume
        # every native picture if there was exactly one extra before lift.
        for start, end in ((124, 145), (608, 642)):
            if result[start]-result[start-1] != 2 or result[end] != result[end-1]:
                continue
            if not all(result[j] == result[j-1]+1 for j in range(start+1, end)):
                continue
            result[start:end] = [j-1 for j in result[start:end]]
    if name == 'todo' and result[344] == result[343] and result[346]-result[343] == 3:
        # The two in-between presentations are available at the tail of
        # the checklist insertion. Consume them in display order.
        result[344:346] = [result[343]+1, result[343]+2]
    if name == 'animated_emoji' and len(mapping) == 450:
        # Under load a duplicate can be encoded with a different PTS.
        # Use the preceding spare only if it actually splits the movement.
        for i in (198, 205):
            a, b, c = result[i-2:i+1]
            if b-a != 2 or c-b != 1:
                continue
            views = luminance(source, a, c, bottom=True)
            before, after, hold = np.abs(np.diff(views, axis=0)).mean((1, 2))
            if hold < .08 and min(before, after) > .25:
                result[i-1] -= 1
    return result


def wolf_step(held, later):
    """Restore the skipped pose of the incoming animated sticker."""
    from rlottie_python import LottieAnimation
    from pathlib import Path
    asset = Path(__file__).resolve().parents[2]/'review9/ios17/assets/wolf.tgs'
    source = LottieAnimation.from_tgs(str(asset))
    def stamp(i):
        return np.asarray(source.render_pillow_frame(i, width=348, height=348))
    def red(frame):
        return cv.subtract(frame[:, :, 0], frame[:, :, 1])
    first, middle, last = (stamp(i) for i in (23, 24, 25))
    found = []
    for image, reference in ((held, first), (later, last)):
        score = cv.matchTemplate(red(image[335:860, :444]), red(reference), cv.TM_CCOEFF_NORMED)
        _, confidence, _, (x, y) = cv.minMaxLoc(score)
        if confidence < .97:
            return
        found.append((x,y+335))
    if found[0] != found[1]:
        return
    x, y = found[0]
    patch = held[y:y+348,x:x+348]
    adjacent = later[y:y+348,x:x+348]
    # The uncovered background is local to this take. Restore it only
    # along the old silhouette, using its next transparent position.
    kernel = np.ones((5,5), 'u1')
    before = cv.dilate(first[:,:,3], kernel)
    after = cv.dilate(last[:,:,3], kernel)
    bg = np.where((before > after)[:,:,None], adjacent, patch)
    gap = (np.minimum(before, after) > 8) & (middle[:,:,3] < 250)
    if gap.any():
        visible = (np.minimum(before,after) <= 8).astype('f')
        density = cv.GaussianBlur(visible, (21,21), 4)
        rgb = cv.GaussianBlur(visible[:,:,None]*bg, (21,21), 4)
        valid = gap & (density > .015)
        bg[valid] = np.clip(rgb[valid]/density[valid,None],0,255).astype('u1')
    # Match the simulator's color space and texture filtering using
    # opaque pixels of the previous real pose, excluding the wallpaper.
    def rgb_features(pixels):
        rgb = pixels.astype('f') / 255.
        return np.column_stack([rgb, rgb*rgb, np.ones(len(rgb), 'f')])
    sample = cv.erode(first[:,:,3], kernel) > 253
    shader = cv.GaussianBlur(first[:,:,:3], (5,5), .73)
    color = np.linalg.lstsq(rgb_features(shader[sample]), patch[sample].astype('f'), rcond=.0001)[0]
    artwork = np.clip(np.einsum('ij,jk->ik', rgb_features(middle[:,:,:3].reshape(-1,3)),color).reshape(348,348,3),0.,255.)
    alpha = middle[:,:,3:4].astype('f')/255.
    image = bg*(1-alpha)+artwork*alpha
    filtered = cv.GaussianBlur(image,(5,5),.73)
    paint = cv.dilate(middle[:,:,3],kernel)>0
    patch[:] = np.rint(np.where(paint[:,:,None],filtered,image)).astype('u1')


def sticker_phases(stream):
    # Retain the full localized screen. Only if 918 and 919 are the
    # same sticker presentation do we check for a missing TGS pose.
    for i, frame in enumerate(stream):
        if i == 918:
            previous = frame[335:860, :444].copy()
        elif i == 919:
            held = frame
            continue
        elif i == 920:
            if np.abs(previous.astype('i2') - held[335:860, :444]).mean() < .12:
                wolf_step(held, frame)
            yield held
        yield frame
