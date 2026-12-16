#!/usr/bin/env python3
"""Maps a raw simulator take of a scripted clip onto a constant 60 fps intermediate, by timestamp.

    normalize_take.py <out dir> [--raw take.raw.mp4] [--out take.mp4] [--log autopilot.log] [--loop] [--allow-bad] [--static]

`<out dir>` is the autopilot's `--demo-script-out` directory: it holds `autopilot.log` (what the app did, in clip
seconds), `taps.json` and the recording `take.raw.mp4` made by `record_ios.sh`. The script's `duration`, `lead` and
`tail` are read from the log's `positioned` line.

Frame 0 of the clip is `go + lead` in the app's clock, which the recording does not carry. It is found from the first
beat that touches the screen: the first captured frame that differs from the stillness before it is that beat's
reaction, so frame 0 = (its time in the take) − (the beat's logged `actual` time). `taps.json` (written by the app
with each finger's touch-down time) is then retimed: every visible tap or press whose touch-down follows a still
screen gets the time of its own first visible reaction (the first captured frame that changes after the touch-down),
so `finish_clip.py` lands each ring one frame before the app reacts also when the taps' latencies differ (a tap that
builds a heavy screen reacts later than the tap that dismisses it). The anchor beat keeps its logged time exactly; a
tap during motion keeps it too. The app's own file stays beside it as `taps.logged.json` (--no-retime keeps it as is).

A still clip (no finger beat, or --static; e.g. folder_tags, whose spotlight is added in post): the screen never
changes, so no frame can anchor the clock and none has to — every slot shows the last captured frame (the most
settled picture); the run fails if the capture moves at all.

A clip whose screen never rests (away_message: the greeting sticker animates throughout) anchors and retimes on a
region of the screen instead: `--anchor-region x,y,w,h` (pt of the 402-pt screen) restricts the stillness/motion
analysis of the first reaction and of the ring retiming to that rectangle (the composer band, say), while the drop,
repeat and seam checks keep looking at the whole frame; `--anchor-beat` names the beat whose reaction is the first
change there (a `type` beat is fine: it need not be a finger), and `--still` shortens the stillness a reaction must
follow. A `tap` logged with `"touch": false` (a ring without a touch) never anchors by itself.

Re-timing (ported from tools/promo-demo/quote-replies/finish.py): simctl writes a frame whenever the screen changes,
with jittery timestamps (a 60 Hz animation lands anywhere within ±½ refresh of its slot), so a plain `fps=60` resample
picks one frame twice here and skips one there. Instead every 60 fps slot takes the earliest captured frame it has not
used yet among those that appeared by the middle of the slot and are at most a refresh old; with no such frame the
slot repeats the previous one (nothing moved, or the simulator really skipped). Frames pass through untouched
(rawvideo) and are encoded once: H.264 yuv420p, CRF 14, with the take's own colour tags (Display P3 primaries, sRGB
transfer, BT.709 matrix).

Checks, printed, failing the run with exit code 2 unless --allow-bad:
1. dropped frames: holes in a steady 60 Hz run of the raw capture (pauses between motions are only listed);
2. output frames identical to their predecessor where the take moves at 60 Hz;
3. with --loop, the seam: the clip's first frame against the frame on screen at frame 0 + duration.
It also prints the autopilot's scheduled-vs-actual table (every beat, in frames of the clip).
"""
import argparse
import json
import os
import subprocess
import sys

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
FPS = 60
SMALL_WIDTH = 201


def run(args):
    return subprocess.run(args, capture_output=True, text=True, check=True)


def probe(path):
    out = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height,r_frame_rate,avg_frame_rate,codec_name,pix_fmt,color_primaries,color_transfer,color_space:format=duration",
               "-of", "json", path]).stdout
    data = json.loads(out)
    stream = data["streams"][0]
    stream["duration"] = float(data["format"]["duration"])
    return stream


def frame_times(path):
    out = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time", "-of", "csv=p=0", path]).stdout
    return [float(line.strip(",")) for line in out.split() if line.strip(",")]


def detect_sync_bar(raw, info, screen_width_pt):
    """Detect OfflineDemoSyncBar (#FF00FF frame 0, #00FFFF frame 1) in the out-of-crop margin.
    Returns (frame_index, margin_side) where margin_side is 'bottom' or 'top', or (None, None)."""
    width, height = int(info["width"]), int(info["height"])
    scale = float(width) / float(screen_width_pt)
    screen_h_pt = float(height) / scale
    # Probe bottom margin (region="top" clips) first, then top margin (region="bottom" clips)
    probes = [
        ("bottom", (max(4, int(round(48 * scale))), max(4, int(round(8 * scale))),
                    int(round(16 * scale)), max(0, int(round((screen_h_pt - 14.0) * scale))))),
        ("top", (max(4, int(round(48 * scale))), max(4, int(round(8 * scale))),
                 int(round(16 * scale)), int(round(6.0 * scale)))),
    ]
    for side, (cw, ch, cx, cy) in probes:
        if cx + cw > width or cy + ch > height:
            continue
        cmd = [FFMPEG, "-v", "error", "-i", raw, "-fps_mode", "passthrough",
               "-vf", f"crop={cw}:{ch}:{cx}:{cy},scale=4:2:flags=area,format=rgb24",
               "-f", "rawvideo", "-"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        frame_bytes = 4 * 2 * 3
        idx = 0
        found = None
        while True:
            buf = proc.stdout.read(frame_bytes)
            if len(buf) < frame_bytes:
                break
            r = sum(buf[0::3]) / 8.0
            g = sum(buf[1::3]) / 8.0
            b = sum(buf[2::3]) / 8.0
            if r > 200.0 and g < 65.0 and b > 200.0:
                found = idx
                break
            idx += 1
        proc.stdout.close()
        proc.kill()
        if found is not None:
            return found, side
    return None, None


def frame_steps(path, crop=None):
    """(mean, max) grey-level difference of every decoded frame to the previous one (first frame: 0, 0); `crop` =
    (w, h, x, y) in pixels of the take restricts the comparison to that rectangle."""
    prefix = "crop=%d:%d:%d:%d," % crop if crop else ""
    out = run([FFMPEG, "-v", "error", "-i", path, "-vf",
               prefix + "scale=%d:-2:flags=area,format=gray,tblend=all_mode=difference,signalstats,metadata=print:file=-" % SMALL_WIDTH,
               "-fps_mode", "passthrough", "-f", "null", "-"]).stdout
    steps = [(0.0, 0.0)]
    current = None
    for line in out.splitlines():
        if line.startswith("frame:"):
            current = [0.0, 0.0]
            steps.append(current)
        elif "lavfi.signalstats.YAVG=" in line and current is not None:
            current[0] = float(line.split("=", 1)[1])
        elif "lavfi.signalstats.YMAX=" in line and current is not None:
            current[1] = float(line.split("=", 1)[1])
    return [tuple(s) for s in steps]


def compare_frames(path, index_a, index_b):
    """Mean and max grey-level difference of two decoded frames of `path`, by index, at full size."""
    graph = ("[0:v]select=eq(n\\,%d),setpts=PTS-STARTPTS,format=gray[a];[1:v]select=eq(n\\,%d),setpts=PTS-STARTPTS,format=gray[b];"
             "[a][b]blend=all_mode=difference,signalstats,metadata=print:file=-" % (index_a, index_b))
    out = run([FFMPEG, "-v", "error", "-i", path, "-i", path, "-filter_complex", graph, "-fps_mode", "passthrough",
               "-frames:v", "1", "-f", "null", "-"]).stdout
    values = {}
    for line in out.splitlines():
        if "lavfi.signalstats." in line:
            key, value = line.split("lavfi.signalstats.", 1)[1].split("=", 1)
            values[key] = float(value)
    return values.get("YAVG", -1.0), values.get("YMAX", -1.0)


def first_motion_after_stillness(times, steps, still_seconds, threshold):
    still_since = None
    previous = None
    for time, (_, peak) in zip(times, steps):
        if peak <= threshold:
            if still_since is None:
                still_since = time
        else:
            if still_since is not None and time - still_since >= still_seconds:
                return time
            # simctl writes a frame only when the screen changes: a gap in the capture is stillness too (folder_tags
            # stage 2: the only motion is the title's emoji status, at rest for seconds before its beat restarts it)
            if previous is not None and time - previous >= still_seconds + 1.0 / FPS:
                return time
            still_since = None
        previous = time
    return None


def slot_frames(times, start, count, steps=None, threshold=4.0):
    """Joint DP frame selector mapping variable-rate simctl frames onto constant 60 fps slots.

    Unlike the old greedy picker (which turned any 1-ms render jitter past slot+half into a zero-diff hold followed by
    a frame skip / 30 Hz barcode), this jointly minimizes squared time error plus strong penalties for repeating a frame
    when a new visual frame was captured nearby or skipping over captured visual frames during steady 60 Hz motion.
    Every picked frame is monotonic (never goes backwards) and within +-1.25 slots of its target timestamp.
    """
    import bisect
    n = len(times)
    if n == 0 or count <= 0:
        return []
    slot_dt = 1.0 / FPS
    # Visual picture id: increments when a captured frame actually differs from the previous one
    pid = [0] * n
    if steps is not None and len(steps) == n:
        for i in range(1, n):
            mean_d, peak_d = steps[i]
            changed = (peak_d > threshold) or (mean_d > 0.08)
            pid[i] = pid[i - 1] + (1 if changed else 0)
    else:
        pid = list(range(n))

    # Build candidate raw frame indices for each output slot k
    max_shift = 1.25 * slot_dt
    cands = []
    due_pid = []
    for k in range(count):
        target = start + k * slot_dt
        lo = bisect.bisect_left(times, target - max_shift)
        hi = bisect.bisect_right(times, target + max_shift)
        # Always include the latest frame at or before target so static stretches have a valid hold frame
        at_or_before = bisect.bisect_right(times, target + 0.5 * slot_dt) - 1
        at_or_before = max(0, min(n - 1, at_or_before))
        c_set = set(range(lo, hi))
        c_set.add(at_or_before)
        if at_or_before + 1 < n and times[at_or_before + 1] <= target + max_shift:
            c_set.add(at_or_before + 1)
        c_list = sorted(c_set)
        cands.append(c_list)
        # Newest visual picture available within the slot's tolerance (+0.85 slot)
        late = bisect.bisect_right(times, target + 0.85 * slot_dt) - 1
        due_pid.append(pid[late] if late >= 0 else 0)

    # Dynamic programming over candidate index per slot
    INF = 1e18
    repeat_cost = 6.0   # strongly avoid repeating a picture when a newer picture exists
    skip_cost = 2.5     # avoid skipping distinct visual frames during 60 Hz motion
    prev_c = cands[0]
    t0 = start
    prev_cost = [((times[i] - t0) / slot_dt) ** 2 for i in prev_c]
    # Prefer the exact frame on screen at start (at_or_before t0 + half) for slot 0
    for idx, i in enumerate(prev_c):
        if times[i] > t0 + 0.5 * slot_dt:
            prev_cost[idx] += 3.0
    back = [None] * count

    for k in range(1, count):
        target = start + k * slot_dt
        cur_c = cands[k]
        cur_cost = [INF] * len(cur_c)
        cur_back = [0] * len(cur_c)
        base_err = [((times[i] - target) / slot_dt) ** 2 for i in cur_c]
        # Don't penalize a frame whose timestamp is older than target when no newer frame was captured (static hold)
        for ci, i in enumerate(cur_c):
            if times[i] < target - max_shift:
                base_err[ci] = 0.0
        dpid = due_pid[k]
        for ci, i in enumerate(cur_c):
            best_v = INF
            best_p = 0
            pi_i = pid[i]
            b_err = base_err[ci]
            for pi, j in enumerate(prev_c):
                if j > i:
                    break
                v = prev_cost[pi] + b_err
                dp = pi_i - pid[j]
                if dp == 0:
                    # Repeated same picture: penalize if a newer picture is already due for this slot
                    if dpid > pid[j]:
                        v += repeat_cost
                elif dp > 1:
                    # Skipped intermediate visual frames: small penalty per skipped distinct frame
                    v += skip_cost * (dp - 1)
                if v < best_v:
                    best_v = v
                    best_p = pi
            cur_cost[ci] = best_v
            cur_back[ci] = best_p
        back[k] = cur_back
        prev_c = cur_c
        prev_cost = cur_cost

    # Backtrack optimal monotonic frame assignment
    best_last = min(range(len(prev_cost)), key=lambda idx: prev_cost[idx])
    mapping = [0] * count
    idx = best_last
    for k in range(count - 1, -1, -1):
        mapping[k] = cands[k][idx]
        if k > 0:
            idx = back[k][idx]
    return mapping


def encode(raw, info, mapping, out):
    width, height = info["width"], info["height"]
    frame_size = width * height * 3 // 2
    # The demuxer's time base for the pipe: a coarser one would merge two captures within one tick and drop one.
    decoder = subprocess.Popen([FFMPEG, "-v", "error", "-i", raw, "-fps_mode", "passthrough", "-enc_time_base", "1/6000",
                                "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    # The pixels are the take's own, so the intermediate carries the take's colour description: simctl records Display
    # P3 primaries with the sRGB transfer (matrix BT.709, limited range). The finisher converts to the delivery tags.
    colour = [info.get("color_primaries") or "smpte432", info.get("color_transfer") or "iec61966-2-1", info.get("color_space") or "bt709"]
    encoder = subprocess.Popen([FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "%dx%d" % (width, height),
                                "-r", str(FPS), "-color_primaries", colour[0], "-color_trc", colour[1], "-colorspace", colour[2], "-color_range", "tv",
                                "-i", "-", "-c:v", "libx264", "-threads", "4", "-preset", "ultrafast", "-crf", "0", "-pix_fmt", "yuv420p",
                                "-x264-params", "colorprim=%s:transfer=%s:colormatrix=%s:range=tv" % tuple(colour),
                                "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    last_needed = max(mapping)
    index = 0
    position = 0
    while index <= last_needed:
        frame = decoder.stdout.read(frame_size)
        if len(frame) < frame_size:
            break
        while position < len(mapping) and mapping[position] == index:
            encoder.stdin.write(frame)
            position += 1
        index += 1
    decoder.stdout.close()
    decoder.kill()
    encoder.stdin.close()
    encoder.wait()
    return position


def parse_log(path):
    """The recorded pass of autopilot.log: the `positioned`/`go`/`done` fields and the beats (warm-up lines skipped)."""
    info = {"positioned": {}, "go": {}, "done": {}, "beats": [], "errors": [], "geometry": {}, "missing": []}
    with open(path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.rstrip("\n")
            if line.startswith("warmup "):
                continue
            for key in ("positioned", "go", "done"):
                if line.startswith(key + " {"):
                    try:
                        info[key] = json.loads(line[len(key) + 1:])
                    except ValueError:
                        pass
            if line.startswith("beat {"):
                try:
                    info["beats"].append(json.loads(line[5:]))
                except ValueError:
                    pass
            elif line.startswith("error:"):
                info["errors"].append(line)
            elif line.startswith("geometry "):
                label = line[len("geometry "):].split(":", 1)[0]
                info["geometry"][label] = line
    info["missing"] = info["positioned"].get("missingSelectors", [])
    return info


FINGER_ACTIONS = ("tap", "longPress", "press", "hold", "drag", "swipe", "back")


def retime_taps(out_dir, times, steps, start, still_seconds, threshold, max_lag=0.4):
    """Rewrites the `t` of each visible tap or press of taps.json to its own visible reaction. The app logs the
    touch-down time; on the clip's clock (frame 0 = the anchor beat's reaction) that nominal time is the touch-down
    plus the anchor's own latency, so a tap's real reaction lies anywhere from `max_lag` before the nominal time (a
    control that reacts sooner than the anchor did) to a second after it. The reaction is the first captured frame in
    that window that changes after `still_seconds` of stillness, never earlier than the previous tap's reaction; a
    tap without such a frame (the screen was still moving) keeps the logged time, as every drag does. The anchor
    beat's reaction is frame 0's definition, so its time does not move. Returns one (tap, new t or None, reason)
    per visible tap."""
    path = os.path.join(out_dir, "taps.json")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as fh:
        document = json.load(fh)
    half = 0.5 / FPS
    results = []
    changed = False
    previous_reaction = None
    for tap in sorted(document.get("taps", []), key=lambda tap: float(tap.get("t", 0.0))):
        if tap.get("kind", "tap") not in ("tap", "press") or "t" not in tap:
            continue
        logged = float(tap["t"])
        nominal = start + logged
        lower = nominal - max_lag
        if previous_reaction is not None:
            lower = max(lower, previous_reaction + half)
        reaction = None
        for i in range(1, len(times)):
            if times[i] <= lower or steps[i][1] <= threshold:
                continue
            if times[i] > nominal + 1.0:
                break
            still = all(steps[j][1] <= threshold for j in range(1, i) if times[j] >= times[i] - still_seconds)
            if still:
                reaction = times[i]
                break
        previous_reaction = reaction if reaction is not None else nominal
        if reaction is None:
            results.append((tap, None, "no change after %.2f s of stillness between %.3f and %.3f s of the clip" % (still_seconds, lower - start, logged + 1.0)))
            continue
        new_t = round(reaction - start, 3)
        results.append((tap, new_t, None))
        if abs(new_t - logged) > 0.0005:
            tap["t"] = new_t
            changed = True
    if changed:
        os.replace(path, os.path.join(out_dir, "taps.logged.json"))
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(document, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return results


def anchor_beat(beats):
    """The beat whose visible reaction anchors frame 0: the first tap or press (their highlight shows on the
    touch-down); a drag only if nothing else comes first (its first visible motion follows the touch-down by the
    finger's settle time and the pan's slop: pass --anchor-offset, measured once on the take)."""
    for beat in beats:
        if beat.get("action") in ("tap", "longPress", "press", "hold", "back") and "x" in beat and beat.get("touch") is not False:
            return beat
    for beat in beats:
        if beat.get("action") in FINGER_ACTIONS and "x" in beat:
            print("note: the first finger beat is a %s; its first visible motion lags the touch-down (use --anchor-offset)" % beat.get("action"))
            return beat
    return None


def print_beat_table(beats, start_frame=0):
    print("beat  action      scheduled   actual   delta  frame  target")
    worst = 0.0
    for beat in beats:
        scheduled = float(beat.get("scheduled", 0.0))
        actual = float(beat.get("actual", 0.0))
        delta = actual - scheduled
        worst = max(worst, abs(delta))
        print("%4d  %-10s  %8.3f  %7.3f  %+5.1fms  %5d  %s" % (int(beat.get("beat", 0)), beat.get("action", "?"), scheduled, actual,
                                                            delta * 1000.0, int(round(actual * FPS)), beat.get("target", "")))
    frames = worst * FPS
    print("worst |actual - scheduled|: %.1f ms = %.2f frames%s" % (worst * 1000.0, frames, "" if frames <= 1.0 else "  (MORE THAN ONE FRAME)"))
    return worst


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out_dir")
    parser.add_argument("--raw", help="the simctl recording (default <out dir>/take.raw.mp4)")
    parser.add_argument("--out", help="the constant 60 fps intermediate (default <out dir>/take.mp4)")
    parser.add_argument("--log", help="the autopilot log (default <out dir>/autopilot.log)")
    parser.add_argument("--duration", type=float, help="override the script's duration (seconds)")
    parser.add_argument("--still", type=float, default=0.35, help="stillness that must precede the first beat (seconds)")
    parser.add_argument("--threshold", type=float, default=12.0, help="grey-level step that counts as motion")
    parser.add_argument("--anchor-beat", type=int, help="the beat whose reaction is the first motion (default: the first tap or press)")
    parser.add_argument("--anchor-offset", type=float, default=0.0, help="seconds between the anchor beat's touch-down and its first visible change (0 for a highlight)")
    parser.add_argument("--frame0", type=float, default=None, help="frame 0's time in the take (s), measured by hand from a clear event of the log; overrides the anchor search (a clip whose screen never rests anywhere)")
    parser.add_argument("--anchor-region", help="x,y,w,h in pt of the screen: the first reaction and the ring retiming look only at this rectangle (a clip whose screen never rests)")
    parser.add_argument("--screen-width-pt", type=float, default=402.0, help="the screen's width in pt (px/pt = take width / this)")
    parser.add_argument("--loop", action="store_true", help="check that the frame at frame 0 + duration equals frame 0")
    parser.add_argument("--static", action="store_true", help="a still clip: repeat the last captured frame (implied when no beat touches the screen)")
    parser.add_argument("--no-retime", action="store_true", help="keep taps.json as the app wrote it (touch-down times) instead of each tap's own reaction")
    parser.add_argument("--allow-bad", action="store_true")
    args = parser.parse_args()

    out_dir = args.out_dir
    raw = args.raw or os.path.join(out_dir, "take.raw.mp4")
    out = args.out or os.path.join(out_dir, "take.mp4")
    log_path = args.log or os.path.join(out_dir, "autopilot.log")
    if not os.path.exists(raw):
        print("no recording at %s" % raw)
        return 1
    if not os.path.exists(log_path):
        print("no autopilot log at %s" % log_path)
        return 1

    log = parse_log(log_path)
    if log["errors"]:
        print("the autopilot reported errors:")
        for line in log["errors"]:
            print("  " + line)
    if log["missing"]:
        print("private touch selectors missing in this iOS: %s" % ", ".join(log["missing"]))
    positioned = log["positioned"]
    duration = args.duration or float(positioned.get("duration", 0.0))
    lead = float(positioned.get("lead", 0.5))
    tail = float(positioned.get("tail", 0.5))
    if duration <= 0.0:
        print("the log carries no duration (no `positioned` line?); pass --duration")
        return 1
    if not log["beats"]:
        print("the log has no recorded beats")
        return 1

    print("autopilot: %d beats, duration %.2f s, lead %.2f s, tail %.2f s, go by %s" % (len(log["beats"]), duration, lead, tail, log["go"].get("source", "?")))
    worst = print_beat_table(log["beats"])

    info = probe(raw)
    times = frame_times(raw)
    sync_idx, sync_side = (None, None)
    if not args.static and args.frame0 is None:
        sync_idx, sync_side = detect_sync_bar(raw, info, args.screen_width_pt)

    anchor = None
    still = args.static
    if not still:
        if args.anchor_beat is not None:
            anchor = next((b for b in log["beats"] if int(b.get("beat", -1)) == args.anchor_beat), None)
        else:
            anchor = anchor_beat(log["beats"])
        if anchor is None and sync_idx is None:
            if any(b.get("action") in FINGER_ACTIONS for b in log["beats"]):
                print("no finger beat to anchor frame 0 on; pass --anchor-beat")
                return 1
            print("no beat touches the screen: a still clip (every slot shows the last captured frame; --anchor-beat for a moving one)")
            still = True

    # Exclude the out-of-crop sync bar strip from frame_steps so its 2-frame flash never perturbs motion/seam stats
    steps_crop = None
    if sync_side == "bottom":
        steps_crop = (int(info["width"]), int(info["height"]) - 72, 0, 0)
    elif sync_side == "top":
        steps_crop = (int(info["width"]), int(info["height"]) - 72, 0, 72)
    steps = frame_steps(raw, crop=steps_crop)
    if len(steps) != len(times):
        if abs(len(steps) - len(times)) <= 2:
            m = min(len(times), len(steps))
            times, steps = times[:m], steps[:m]
        else:
            print("frame count mismatch: %d timestamps, %d decoded frames" % (len(times), len(steps)))
            return 1
    anchor_steps = steps
    if args.anchor_region:
        x, y, w, h = [float(v) for v in args.anchor_region.split(",")]
        scale = float(info["width"]) / args.screen_width_pt
        crop = (int(round(w * scale)), int(round(h * scale)), int(round(x * scale)), int(round(y * scale)))
        anchor_steps = frame_steps(raw, crop)
        if len(anchor_steps) != len(times):
            if abs(len(anchor_steps) - len(times)) <= 2:
                m = min(len(times), len(steps), len(anchor_steps))
                times, steps, anchor_steps = times[:m], steps[:m], anchor_steps[:m]
            else:
                print("frame count mismatch in the anchor region: %d timestamps, %d decoded frames" % (len(times), len(anchor_steps)))
                return 1
        print("anchor region %s pt = %dx%d px at (%d, %d): the first reaction and the ring retiming look only there" % (args.anchor_region, crop[0], crop[1], crop[2], crop[3]))
    print("raw: %sx%s %s %s, %d frames over %.2f s (first frames at %s)" % (info["width"], info["height"], info["codec_name"], info["pix_fmt"], len(times), times[-1],
                                                                            ", ".join("%.3f" % t for t in times[:4])))
    count = int(round(duration * FPS))
    motion = None
    if still:
        moving = [i for i in range(1, len(steps)) if steps[i][1] > args.threshold]
        if moving:
            print("the take is not still: %d of %d captured frames change (first at %.3f s, step %.0f); a still clip must not move" % (len(moving), len(times), times[moving[0]], steps[moving[0]][1]))
            if not args.allow_bad:
                return 2
        start = times[-1]
        mapping = [len(times) - 1] * count
        print("still take: %d captured frames; frame %d (%.3f s of the take) fills all %d slots" % (len(times), len(times) - 1, start, count))
    else:
        anchor_time = (float(anchor["actual"]) + args.anchor_offset) if anchor is not None else 0.0
        if args.frame0 is not None:
            motion = args.frame0 + anchor_time
            start = args.frame0
            print("frame 0 given by hand: %.3f s of the take" % args.frame0)
        elif sync_idx is not None and sync_idx < len(times):
            start = times[sync_idx]
            motion = start + anchor_time
            print("sync bar (%s margin) locked frame 0 at raw frame %d = %.3f s of the take" % (sync_side, sync_idx, start))
        else:
            motion = first_motion_after_stillness(times, anchor_steps, args.still, args.threshold)
            if motion is None:
                if len(times) >= 2 and times[0] >= args.still:
                    # The recorder wrote its first frame only when the screen first changed.
                    motion = times[0]
                    print("note: no still frames before the first change; the first captured frame (%.3f s) is taken as the first reaction" % motion)
                else:
                    print("no motion after %.2f s of stillness: the recorder must start before `go` and the lead must be still" % args.still)
                    return 1
            start = motion - anchor_time
            print("first reaction (beat %d, %s %s, actual %.3f s) at %.3f s of the take -> frame 0 at %.3f s" % (int(anchor.get("beat", 0)), anchor.get("action"), anchor.get("target", ""), anchor_time, motion, start))
        if start < 0.0:
            print("frame 0 lies before the recording started (%.3f s): the lead is too short for the recorder's start" % start)
            if not args.allow_bad:
                return 2
            start = 0.0
        mapping = slot_frames(times, start, count, steps=steps, threshold=min(4.0, args.threshold * 0.5))
    end = start + duration
    if not still and end > times[-1] + 0.5:
        print("note: the picture is still from %.2f s of the take on; the clip holds it to %.2f s" % (times[-1], end))
    with open(os.path.join(out_dir,"mapping.json"),"w") as fh: json.dump(mapping,fh)
    written = encode(raw, info, mapping, out)
    out_info = probe(out)
    print("out: %sx%s %s %s, %d frames = %.3f s at %s fps -> %s" % (out_info["width"], out_info["height"], out_info["codec_name"], out_info["pix_fmt"], written, written / FPS, out_info["r_frame_rate"], out))

    failures = []
    window = [i for i, t in enumerate(times) if start <= t <= end]

    def steady(i):
        return 0 < i < len(times) and times[i] - times[i - 1] <= 0.020 and steps[i][1] > args.threshold

    drops, pauses = [], []
    for i in window[1:]:
        gap = times[i] - times[i - 1]
        if gap <= 0.030:
            continue
        around = [steps[j][0] for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(steps)]
        jump = bool(around) and steps[i][0] > 2.0 * sorted(around)[len(around) // 2]
        if steady(i - 1) and steady(i - 2) and steady(i + 1) and steady(i + 2) and (gap <= 0.1 or jump):
            drops.append((times[i - 1] - start, gap))
        elif gap > 0.034 and steps[i][1] > args.threshold:
            pauses.append((times[i - 1] - start, gap))
    moving = sum(1 for i in window if steps[i][1] > args.threshold)
    print("1. raw: %d frames over the clip (%d moving); %d dropped frames inside steady motion" % (len(window), moving, len(drops)))
    for at, gap in drops[:12]:
        print("   drop: %.1f ms at %.3f s of the clip" % (gap * 1000.0, at))
    for at, gap in pauses[:12]:
        print("   (pause, not a drop: %.1f ms without a change at %.3f s)" % (gap * 1000.0, at))
    if drops:
        failures.append("dropped frames")

    out_steps = frame_steps(out)
    repeats, slow = [], []
    for k in range(1, len(out_steps) - 1):
        if out_steps[k][1] <= 2.0 and out_steps[k - 1][1] > args.threshold and out_steps[k + 1][1] > args.threshold:
            raw_index = mapping[k]
            if steady(raw_index) and steady(raw_index + 1) and steady(raw_index + 2):
                repeats.append(k)
            else:
                slow.append(k)
    distinct = sum(1 for a, b in zip(mapping, mapping[1:]) if a != b)
    print("2. out: %d of %d slots show a new frame; %d repeated frames inside 60 Hz motion" % (distinct, len(mapping) - 1, len(repeats)))
    for k in repeats[:12]:
        print("   frame %d (%.3f s) repeats frame %d" % (k, k / FPS, k - 1))
    if slow:
        print("   (%d repeats where the picture itself changed less often: %s)" % (len(slow), ", ".join("%.3f s" % (k / FPS) for k in slow[:12])))
    if repeats:
        failures.append("repeated frames inside 60 Hz motion")

    if args.loop:
        seam_index = max([i for i, t in enumerate(times) if t <= end + 0.5 / FPS] or [0])
        seam_mean, seam_max = compare_frames(raw, mapping[0], seam_index)
        print("3. seam: first frame vs the frame on screen at frame 0 + %.1f s: mean %.3f, max %.0f" % (duration, seam_mean, seam_max))
        if seam_mean > 0.5:
            failures.append("loop seam")
    if "start" in log["geometry"] and "end" in log["geometry"]:
        same = log["geometry"]["start"].split(":", 1)[1] == log["geometry"]["end"].split(":", 1)[1]
        print("geometry start == end: %s" % ("yes" if same else "no (fine unless the clip loops)"))

    retimed = []
    if not still and not args.no_retime:
        retimed = retime_taps(out_dir, times, anchor_steps, start, args.still, args.threshold)
        if retimed:
            print("4. taps.json: each visible tap at its own reaction (ring lands one frame before it)")
            for tap, new_t, reason in retimed:
                if new_t is None:
                    print("   %s at (%s, %s): logged t %.3f kept (%s)" % (tap.get("kind", "tap"), tap.get("x"), tap.get("y"), float(tap["t"]), reason))
                else:
                    print("   %s at (%s, %s): t %.3f -> frame %d%s" % (tap.get("kind", "tap"), tap.get("x"), tap.get("y"), new_t, int(round(new_t * FPS)), "" if abs(new_t - float(tap["t"])) < 0.0005 else " (retimed)"))

    summary = {"frame0_take_seconds": start, "first_reaction_take_seconds": motion, "anchor_beat": anchor.get("beat") if anchor else None, "still": still,
               "raw_frames": len(times), "frames": written, "duration": duration, "worst_beat_delta_ms": worst * 1000.0, "drops": len(drops),
               "repeats": len(repeats), "failures": failures,
               "taps": [{"kind": tap.get("kind", "tap"), "x": tap.get("x"), "y": tap.get("y"), "t": float(tap["t"]), "reaction_frame": int(round(new_t * FPS)) if new_t is not None else None, "kept": reason} for tap, new_t, reason in retimed]}
    with open(os.path.join(out_dir, "take.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)

    if log["errors"]:
        failures.append("autopilot errors")
    if failures:
        print("NOT OK: " + ", ".join(failures))
        return 0 if args.allow_bad else 2
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
