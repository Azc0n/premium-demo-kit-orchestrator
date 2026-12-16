from recorder_adapter import capture_check
FPS=60
def _choose(raw, ts, max_shift_slots, repeat_cost, jitter_slots, small_repeat_cost=1.0, visible_mean=8.0, faint_mean=80.0,
            flicker_cost=0.5, start=None, count=None, starved_share=0.03, starved_cost=25.0):
    import numpy as np
    pts = capture_check.frame_pts(raw)
    small = capture_check.decoded_frames(raw)
    n = min(len(pts), len(small))
    pts, small = pts[:n], small[:n]
    # the codec's flicker: a frame off from both neighbours (every pixel by a level or two) while they agree with each
    # other; shown in a still scene it reads as motion to the per-frame difference test, and the next frame as a hold
    step = np.zeros(n)
    for i in range(1, n):
        step[i] = float(np.abs(small[i].astype(np.int16) - small[i - 1].astype(np.int16)).mean()) * 1000
    flicker = np.zeros(n, dtype=bool)
    for i in range(1, n - 1):
        a, b = step[i], step[i + 1]
        if min(a, b) >= 20:
            across = float(np.abs(small[i + 1].astype(np.int16) - small[i - 1].astype(np.int16)).mean()) * 1000
            flicker[i] = across <= .35 * min(a, b)
    # the recorder's starved frames: VP9 at --bit-rate 10M during a full-screen change (the dust) codes every 12th captured
    # frame in ~12 KB instead of ~150 KB, blocky everywhere with the encoder's tile columns as stripes, for one frame
    # (todo f521/f528/f539, 2026-11-05). Such a frame is off from both neighbours in 8x8 blocks that are still before and
    # after it; it is never chosen while a neighbouring frame can stand in (starved_cost, far above any time error)
    def _blocks(a):
        h, w = a.shape[0] // 8 * 8, a.shape[1] // 8 * 8
        return np.abs(a[:h, :w]).reshape(h // 8, 8, w // 8, 8).mean(axis=(1, 3))
    starved = np.zeros(n, dtype=bool)
    step_b = [None] + [_blocks(small[i].astype(np.int16) - small[i - 1].astype(np.int16)) for i in range(1, n)]
    for i in range(1, n - 1):
        still = _blocks(small[i + 1].astype(np.int16) - small[i - 1].astype(np.int16)) <= 1.5
        if i >= 2:
            still &= step_b[i - 1] <= 1.5
        if i + 2 < n:
            still &= step_b[i + 2] <= 1.5
        starved[i] = float((still & (np.minimum(step_b[i], step_b[i + 1]) >= 4)).mean()) >= starved_share
    del step_b
    pid = np.zeros(n, dtype=np.int64)  # picture id, non-decreasing in capture order
    vid = np.zeros(n, dtype=np.int64)  # visible picture id: the picture has moved since the last one as much as the
    ref = small[0].astype(np.int16)    # per-frame difference test calls motion, above the codec's noise (+-3
                                       # levels), or a faint change of the whole screen has added up (a fade's tail)
    for i in range(1, n):
        cur = small[i].astype(np.int16)
        d = np.abs(cur - small[i - 1].astype(np.int16))
        pid[i] = pid[i - 1] + (int((d > 8).sum()) > 8 or int(d.max()) >= 12)
        vid[i] = vid[i - 1]
        moved = np.abs(cur - ref)
        if float(np.maximum(moved - 3, 0).mean()) * 1000 >= visible_mean or float(moved.mean()) * 1000 >= faint_mean:
            vid[i] += 1
            ref = cur
    del small, ref
    slot, first = ts / FPS, (pts[0] if start is None else float(start))
    if count is None:
        count = int((pts[-1] - first) / slot)
    cands, newest, vnewest, vdue = [], [], [], []
    for k in range(count):
        target = first + k * slot
        lo, hi = np.searchsorted(pts, target - max_shift_slots * slot), np.searchsorted(pts, target + max_shift_slots * slot, side="right")
        c = list(range(lo, hi)) or [int(np.argmin(np.abs(pts - target)))]
        cands.append((c, [((pts[i] - target) / slot) ** 2 + (flicker_cost if flicker[i] else 0) + (starved_cost if starved[i] else 0)
                          for i in c]))
        own = np.searchsorted(pts, target + .5 * slot) - 1  # last frame captured within the slot's own time
        captured = own >= 0 and pts[own] >= target - .5 * slot
        newest.append(pid[own] if captured else -1)
        vnewest.append(vid[own] if captured else -1)
        late = np.searchsorted(pts, target + (.5 + jitter_slots) * slot) - 1  # ... or up to the jitter tolerance after it
        vdue.append(vid[late] if late >= 0 else -1)
    # state: (candidate, whether the slot shows a visibly new picture), cost[k][candidate, new]
    cost, back = [np.stack([np.array(cands[0][1]), np.full(len(cands[0][0]), np.inf)], axis=1)], [None]
    for k in range(1, count):
        (prev, _), (cur, err) = cands[k - 1], cands[k]
        ck, bk = np.full((len(cur), 2), np.inf), np.zeros((len(cur), 2, 2), dtype=np.int64)
        for j, i in enumerate(cur):
            for jj, ii in enumerate(prev):
                if ii >= i:
                    break
                new = int(vid[i] != vid[ii])
                for was_new in (0, 1):
                    c = cost[-1][jj, was_new] + err[j]
                    if not new and (vnewest[k] > vid[ii] or (was_new and vdue[k] > vid[ii]) or (was_new and (vdue[min(count-1,k+1)] > vid[ii]))):
                        c += repeat_cost  # a visible picture shown again although a newer one was due
                    elif pid[i] == pid[ii] and newest[k] > pid[ii]:
                        c += small_repeat_cost  # a small change left out (a 30 fps icon's next picture)
                    if c < ck[j, new]:
                        ck[j, new], bk[j, new] = c, (jj, was_new)
        if not np.isfinite(ck).any():
            raise ValueError("wider search needed")
        cost.append(ck)
        back.append(bk)
    picks = [0] * count
    j, new = np.unravel_index(int(np.argmin(cost[-1])), cost[-1].shape)
    for k in range(count - 1, -1, -1):
        picks[k] = cands[k][0][j]
        if k:
            j, new = back[k][j, new]
    missed = sum(1 for k in range(1, count) if vid[picks[k]] == vid[picks[k - 1]] and (
        vnewest[k] > vid[picks[k - 1]] or (k > 1 and vid[picks[k - 2]] != vid[picks[k - 1]] and vdue[k] > vid[picks[k - 1]])))
    shift = max(abs(pts[picks[k]] - (first + k * slot)) / slot for k in range(count))
    return {"starved": int(starved.sum()), "pid": pid, "picks": picks, "newest": newest, "n": n, "count": count, "missed": missed, "shift": shift}


