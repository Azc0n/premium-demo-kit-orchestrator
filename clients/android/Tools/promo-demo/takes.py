"""Shared processing of a slow-motion promo take (the wallet-stickers pipeline, made generic).

A take is recorded timeScale times slower than real time with the emulator's recorder; here it is sped up with real
captured frames only (normalize: every 60 fps slot one captured frame, chosen jointly), encoded, and checked:
frame-timestamp gaps, the per-frame difference test for holds inside motion, and every frame the stories check
calls repeated looked up in the raw take (report). Used by wallet-stickers/record.py (and gift-delete/record.py on
demo/gift-delete).
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "stories"))
import record as base  # noqa: E402  the stories pipeline: recorder, capture check, encoder settings
import capture_check  # noqa: E402

FPS = base.FPS


def wait_for(dev, needle, timeout, poke=None):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if poke:
            dev.command(poke)
        if dev.wait_for_logcat(needle, timeout=1.5):
            return True
    return False


def step_lateness(log_path, ts):
    """Scheduled vs actual start of every step, from the app's own log ("step <type> at +<ms>ms (profile <at>ms x<ts>)")."""
    import re
    worst, rows = 0.0, []
    for line in open(log_path, encoding="utf-8", errors="replace"):
        m = re.search(r"step (\S+).* at \+(\d+)ms \(profile (\d+)ms", line)
        if m:
            late = (int(m.group(2)) - int(m.group(3)) * ts) / ts
            rows.append((m.group(1), int(m.group(3)), late))
            worst = max(worst, late)
    return worst, rows


def choose(raw, ts, max_shift_slots=1.0, repeat_cost=4.0, jitter_slots=0.5, start=None, count=None):
    """The speed-up's choice of captured frames (see normalize), without writing them: the raw take's timestamps and
    picture ids, the frame each 60 fps slot shows (picks), and the newest picture each slot's own time captured.
    start: the raw time (s) of slot 0 (default: the first captured frame); count: the number of slots (default: to the end)."""
    return _choose(raw, ts, max_shift_slots, repeat_cost, jitter_slots, start=start, count=count)


def frame_size(path):
    """(width, height) of a video's first stream."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                         check=True, capture_output=True, text=True).stdout.strip().split(",")
    return int(out[0]), int(out[1])


def normalize(raw, ts, out, max_shift_slots=1.0, repeat_cost=4.0, jitter_slots=0.5, start=None, count=None):
    """Speed the slow-motion take up to real time with real captured frames only (no interpolation, no blending).
    Returns the choice (choose) for the checks.

    Every 60 fps slot shows one captured frame from within +-max_shift_slots of its time, chosen jointly for the
    whole take by a dynamic program: least squared time error, plus repeat_cost when a slot shows the same picture
    as the slot before although a new picture was captured within the slot's own time (+-0.5 slot) or, while the
    picture is changing (the slot before showed a new one), up to jitter_slots after it. A greedy nearest-frame
    pick aliases against content that changes exactly once per slot (a Lottie at 60 / timeScale fps) and shows one
    picture twice; pulling a change in from a later slot instead (the stories pipeline's +-2 slot search) turns a
    genuinely still slot into motion and leaves a hold behind it. The emulator renders at about 50 Hz and its
    recorder skips a few frames now and then, so such a Lottie's pictures come up to half a slot late, past a
    slot's edge: the tolerance keeps that slot from repeating the picture before in the middle of the motion. Those rules weigh visible pictures:
    a captured frame is visibly new once it differs from the last visibly new one by a mean of 8 (x1000, the
    per-frame difference test's scale) beyond the codec's noise (3 levels a pixel; the noise alone, every pixel off
    by a level, reaches a mean of 50), or by a mean of 80 in all (the tail of a fade, whose 8-bit steps come
    every few captured frames in slow motion: the noise does not add up like that), so the fade counts and a
    30 fps icon alone does not; a frame of the codec's flicker (off from both neighbours, which agree) costs as much
    as 0.7 slot of time error, so a still scene stays still;
    leaving out a smaller change (a picture is new when the capture changes beyond codec noise: more than 8 pixels
    by more than 8 levels, or any pixel by 12+) costs a quarter as much."""
    c = _choose(raw, ts, max_shift_slots, repeat_cost, jitter_slots, start=start, count=count)
    print(f"   speed-up {ts:g}x (joint choice): {c['count']} real-time frames from {c['n']} captured; slots repeating a visible picture "
          f"although a newer one was due: {c['missed']}; max time shift {c['shift']:.2f} slot = {c['shift'] * 1000 / FPS:.0f} ms real time; "
          f"starved captured frames (never shown): {c['starved']}")
    width, height = frame_size(raw)
    frame_bytes = width * height * 3 // 2
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", raw, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{width}x{height}", "-r", str(FPS),
                            "-i", "-", "-c:v", "ffv1", "-pix_fmt", "yuv420p", "-video_track_timescale", str(FPS), out],
                           stdin=subprocess.PIPE)
    want = {}
    for i in c["picks"]:
        want[i] = want.get(i, 0) + 1
    index = 0
    while True:
        buf = dec.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        for _ in range(want.get(index, 0)):
            enc.stdin.write(buf)
        index += 1
    dec.stdout.close()
    dec.wait()
    enc.stdin.close()
    enc.wait()
    if enc.returncode != 0:
        raise SystemExit("ffv1 encode of the sped-up stream failed")
    return c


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
                if ii > i:
                    break
                new = int(vid[i] != vid[ii])
                for was_new in (0, 1):
                    c = cost[-1][jj, was_new] + err[j]
                    if not new and (vnewest[k] > vid[ii] or (was_new and vdue[k] > vid[ii])):
                        c += repeat_cost  # a visible picture shown again although a newer one was due
                    elif pid[i] == pid[ii] and newest[k] > pid[ii]:
                        c += small_repeat_cost  # a small change left out (a 30 fps icon's next picture)
                    if c < ck[j, new]:
                        ck[j, new], bk[j, new] = c, (jj, was_new)
        if not np.isfinite(ck).any():  # no monotonic choice: carry on from the best previous pick
            best = np.unravel_index(int(np.argmin(cost[-1])), cost[-1].shape)
            ck[:, 1] = cost[-1][best] + np.array(err)
            bk[:, 1] = best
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


def classify_repeats(raw, ts, start, out, choice=None):
    """Every frame the capture check counts as repeated during motion in the delivered clip, looked up in the
    speed-up's choice of captured frames (choose): it is the app's own when the raw take holds frames within that
    slot's own time and none shows a newer picture than the one shown (a pause, the second frame of a 30 fps
    animation, the sub-pixel tail of a spring), not a picture the speed-up or the capture dropped."""
    import numpy as np
    c = choice or choose(raw, ts)
    pid, picks, newest = c["pid"], c["picks"], c["newest"]
    dfr = capture_check.decoded_frames(out)
    md = np.array([int(np.abs(dfr[i + 1].astype(np.int16) - dfr[i].astype(np.int16)).max()) for i in range(len(dfr) - 1)])
    identical, clear = md <= 2, md >= 16
    flagged = []
    for s0, length in capture_check.runs(identical):
        if length < 4 and clear[max(0, s0 - 3):s0].any() and clear[s0 + length:s0 + length + 3].any():
            flagged += list(range(s0 + 1, s0 + length + 1))
    own, drops = [], []
    for j in flagged:
        k = start + j
        if 0 < k < len(picks):
            shown, before = pid[picks[k]], pid[picks[k - 1]]
            if shown != before or 0 <= newest[k] <= shown:
                own.append(j)
                continue
        drops.append(j)
    print(f"   repeated frames in the clip: {len(flagged)}; the app's own (the capture has frames in their slot's time, none "
          f"newer than the picture shown): {len(own)}; repeated although a newer picture was captured in time: {len(drops)}"
          + (" at " + ", ".join(f"{j / FPS:.2f}s" for j in drops) if drops else ""))
    return len(drops)


def encode(src, start, end, out):
    pre = f"setpts=N/({FPS}*TB)" if src.endswith(".mov") else f"fps={FPS}"
    base.sh("ffmpeg", "-y", "-v", "error", "-i", src, "-vf", f"{pre},trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS",
            "-frames:v", str(end - start), "-fps_mode", "cfr", "-r", str(FPS), *base.X264_COMMON, out)


FAINT_PEAK = 6.0   # grey levels: a step that changes no 8x8 block by this much is a faint fade, not motion (see finish_clip.py verify)


def holds_in_motion(video, region=None, span=None, label="per-frame difference test", size=None):
    """The per-frame difference test: mean absolute luma difference to the previous frame (x1000, 640x1428). A hold
    is a frame that barely differs from the one before (<= 10) while both neighbours move (>= 30), or differs a
    little (< 20) while both neighbours move a lot (> 100, the coordinator's luma test): a picture shown twice in
    the middle of a motion, whatever its cause (capture, app stall, frame choice). region (x, y, w, h of the
    1280x2856 frame) and span (first, last frame) run it on one part of the picture, where other motion on the
    screen cannot cover a frozen frame."""
    import numpy as np
    full_w, full_h = size or (1280, 2856)
    x, y, w, h = region or (0, 0, full_w, full_h)
    w, h = w // 2, h // 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-fps_mode", "passthrough",
                          "-vf", f"crop={w * 2}:{h * 2}:{x}:{y},scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w)
    d, peak = [0.0], [0.0]
    bh, bw = h // 8, w // 8
    for i in range(1, len(f)):
        ad = np.abs(f[i].astype(np.int16) - f[i - 1].astype(np.int16))
        d.append(float(ad.mean()) * 1000)
        # the largest 8x8-block mean of the step: how strong the change is where it is strongest (grey levels)
        peak.append(float(ad[:bh * 8, :bw * 8].reshape(bh, 8, bw, 8).mean(axis=(1, 3)).max()))
    first, last = span or (1, len(f) - 2)
    cand = [(i, d[i - 1], d[i], d[i + 1]) for i in range(max(1, first), min(last, len(f) - 2) + 1)
            if d[i] <= 10 and min(d[i - 1], d[i + 1]) >= 30 or d[i] < 20 and min(d[i - 1], d[i + 1]) > 100]
    # stage 2 (DECISIONS 5): a hold counts only inside motion one can see — both neighbouring steps change some block by
    # FAINT_PEAK+ levels. A press ripple's slow fade-out (~18 grey levels over ~45 clip frames) has equal frames between
    # steps of 1-4 levels; the mean test alone called them holds, and the ripples had been switched off for it.
    found = [c for c in cand if min(peak[c[0] - 1], peak[c[0] + 1]) >= FAINT_PEAK]
    faint = [c for c in cand if c not in found]
    print(f"   {label}: {len(found)} holds in motion"
          + "".join(f"; frame {i} ({i / FPS:.3f} s): {a:.1f} / {b:.1f} / {c:.1f}" for i, a, b, c in found)
          + (f"; {len(faint)} equal frames inside faint fades not counted (frames {', '.join(str(c[0]) for c in faint[:20])})" if faint else ""))
    return len(found)


def report(r, unproven, args, holds=0):
    """The acceptance test on the delivered clip: no frame gap over --max-gap-ms, no hold inside motion, and no
    repeated frame that the raw take cannot show to be the app's own (classify_repeats), against a small allowance
    (--max-unproven). Distinct fps and ffmpeg's duplicates are printed as well; they count the app's own repeats too
    (an animation the app draws at 30 fps shows each picture twice), so the raw-take classification decides."""
    ok = r["max_gap_ms_during_motion"] <= args.max_gap_ms and unproven <= args.max_unproven and holds == 0
    print(f"   acceptance: max gap {r['max_gap_ms_during_motion']:.0f} ms (<= {args.max_gap_ms:.0f}), repeats not proven the app's "
          f"own {unproven} (<= {args.max_unproven}), holds in motion {holds} (0); distinct fps during motion "
          f"{r['unique_fps_during_motion']:.1f}, ffmpeg duplicates {r['ffmpeg_blackframe_dups_during_motion']} -> {'REAL 60 FPS' if ok else 'NOT SMOOTH'}")
    return ok
