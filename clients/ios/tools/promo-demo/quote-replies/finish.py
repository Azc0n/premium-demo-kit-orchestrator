#!/usr/bin/env python3
"""Cuts the raw simulator take of the quote-replies clip into the loopable deliverable and checks it.

    finish.py raw.mp4 out.mp4 --lead-in 0.47 [--duration 8.0] [--allow-bad]

The take starts on the chat already scrolled to the quote (the autopilot's `lead` of stillness), then the
choreography runs and ends on that same picture. The cut:

- start = the first frame that moves after the opening stillness (the bubble starting to shrink under the long
  press) minus `lead-in` (the profile's `press` plus the context gesture's 0.12 s delay), i.e. the script's t0;
- end   = start + `duration`; the picture on screen at `end` must be the clip's first frame.

Re-timing: simctl writes a frame whenever the screen changes, with jittery timestamps (a 60 Hz animation lands
anywhere within ±½ refresh of its slot), so a plain `fps=60` resample picks one frame twice here and skips one
there. Instead every 60 fps slot takes the earliest captured frame it has not used yet among those that appeared
by the middle of the slot and are at most a refresh old; with no such frame the slot repeats the previous one
(nothing moved, or the simulator really skipped). Frames are passed through untouched (rawvideo) and encoded once:
H.264 yuv420p, CRF 14, with the take's colour tags (Display P3 primaries, sRGB transfer).

Checks, printed, failing the run with exit code 2 unless --allow-bad:
1. dropped frames: holes in a steady 60 Hz run of the raw capture (pauses between motions are only listed);
2. output frames identical to their predecessor where the take moves at 60 Hz;
3. the seam: the clip's first frame against the frame on screen at start + duration.
"""
import argparse
import json
import os
import subprocess
import sys

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
FPS = 60
SMALL = (201, 437)


def run(args):
    return subprocess.run(args, capture_output=True, text=True, check=True)


def probe(path):
    out = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height,r_frame_rate,avg_frame_rate,codec_name,pix_fmt,color_primaries,color_transfer,color_space:format=duration", "-of", "json", path]).stdout
    data = json.loads(out)
    stream = data["streams"][0]
    stream["duration"] = float(data["format"]["duration"])
    return stream


def frame_times(path):
    out = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=pts_time", "-of", "csv=p=0", path]).stdout
    return [float(line.strip(",")) for line in out.split() if line.strip(",")]


def crop_filter(crop_height):
    return "crop=iw:%d:0:0," % crop_height if crop_height else ""


def frame_steps(path, crop_height=None):
    """(mean, max) grey-level difference of every decoded frame to the previous one (first frame: 0, 0), over the
    top `crop_height` pixels when given (the part of the screen the edit keeps)."""
    out = run([FFMPEG, "-v", "error", "-i", path, "-vf",
               crop_filter(crop_height) + "scale=%d:-2:flags=area,format=gray,tblend=all_mode=difference,signalstats,metadata=print:file=-" % SMALL[0],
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
    return steps


def compare_frames(path, index_a, index_b, crop_height=None):
    """Mean and max grey-level difference of two decoded frames of `path`, by index, at full size (top `crop_height`)."""
    crop = crop_filter(crop_height)
    graph = ("[0:v]select=eq(n\\,%d),setpts=PTS-STARTPTS,%sformat=gray[a];[1:v]select=eq(n\\,%d),setpts=PTS-STARTPTS,%sformat=gray[b];"
             "[a][b]blend=all_mode=difference,signalstats,metadata=print:file=-" % (index_a, crop, index_b, crop))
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
    for time, (_, peak) in zip(times, steps):
        if peak <= threshold:
            if still_since is None:
                still_since = time
        else:
            if still_since is not None and time - still_since >= still_seconds:
                return time
            still_since = None
    return None


def slot_frames(times, start, count):
    """The raw frame index shown in each output slot (see the module comment)."""
    half = 0.5 / FPS
    last = max([i for i, t in enumerate(times) if t <= start + half] or [0])
    mapping = []
    for k in range(count):
        slot = start + k / FPS
        if k > 0:
            candidates = [i for i in range(last + 1, len(times)) if times[i] <= slot + half]
            fresh = [i for i in candidates if times[i] >= slot - 1.0 / FPS - half]
            if fresh:
                last = fresh[0]
            elif candidates:
                last = candidates[-1]
        mapping.append(last)
    return mapping


def encode(raw, info, mapping, out, crop_height=None):
    width, height = info["width"], info["height"]
    frame_size = width * height * 3 // 2
    # The demuxer's time base for the pipe: a coarser one would merge two captures within one tick and drop one.
    decoder = subprocess.Popen([FFMPEG, "-v", "error", "-i", raw, "-fps_mode", "passthrough", "-enc_time_base", "1/6000",
                                "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    # The pixels are the take's own, so the clip carries the take's colour description: simctl records Display P3
    # primaries with the sRGB transfer (matrix BT.709, limited range). Tagged BT.709 instead, colours would shift in a
    # colour-managed player or After Effects.
    colour = [info.get("color_primaries") or "smpte432", info.get("color_transfer") or "iec61966-2-1", info.get("color_space") or "bt709"]
    encoder = subprocess.Popen([FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "%dx%d" % (width, height),
                                "-r", str(FPS), "-color_primaries", colour[0], "-color_trc", colour[1], "-colorspace", colour[2], "-color_range", "tv",
                                # yuv420p needs an even height: an odd crop keeps one more row rather than losing one.
                                "-i", "-"] + (["-vf", "crop=iw:%d:0:0" % (crop_height + crop_height % 2)] if crop_height else []) + ["-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw")
    parser.add_argument("out")
    parser.add_argument("--lead-in", type=float, required=True, help="t0 to the first visible motion, seconds")
    parser.add_argument("--duration", type=float, default=8.0)
    parser.add_argument("--still", type=float, default=1.2, help="stillness that must precede the first beat")
    parser.add_argument("--threshold", type=float, default=12.0, help="grey-level step that counts as motion")
    parser.add_argument("--crop-height", type=int, help="pixels the edit keeps from the top: the checks look only there")
    parser.add_argument("--cropped-out", help="also write the clip cropped to --crop-height here")
    parser.add_argument("--allow-bad", action="store_true")
    args = parser.parse_args()

    info = probe(args.raw)
    times = frame_times(args.raw)
    steps = frame_steps(args.raw, args.crop_height)
    if len(steps) != len(times):
        print("frame count mismatch: %d timestamps, %d decoded frames" % (len(times), len(steps)))
        return 1
    print("raw: %sx%s %s %s, %d frames over %.2f s" % (info["width"], info["height"], info["codec_name"], info["pix_fmt"], len(times), times[-1]))
    motion = first_motion_after_stillness(times, steps, args.still, args.threshold)
    if motion is None:
        print("no motion after %.1f s of stillness: is this a take of the clip?" % args.still)
        return 1
    start = max(0.0, motion - args.lead_in)
    end = start + args.duration
    count = int(round(args.duration * FPS))
    print("first beat at %.3f s of the take; clip %.3f–%.3f s (%d frames)" % (motion, start, end, count))
    if end > times[-1] + 0.5:
        print("note: the picture is still from %.2f s of the take on (simctl writes no frame then); the clip holds it" % times[-1])

    mapping = slot_frames(times, start, count)
    written = encode(args.raw, info, mapping, args.out)
    out_info = probe(args.out)
    print("out: %sx%s %s %s, %d frames = %.3f s at %s fps" % (out_info["width"], out_info["height"], out_info["codec_name"], out_info["pix_fmt"], written, written / FPS, out_info["r_frame_rate"]))
    if args.crop_height:
        print("checks cover the top %d px (%.0f pt), the part the edit keeps" % (args.crop_height, args.crop_height / 3.0))
        if args.cropped_out:
            encode(args.raw, info, mapping, args.cropped_out, crop_height=args.crop_height)
            cropped_info = probe(args.cropped_out)
            print("cropped: %sx%s → %s" % (cropped_info["width"], cropped_info["height"], args.cropped_out))

    failures = []

    # 1. Dropped frames. simctl writes a frame only when the screen changes, so a long interval is either a pause
    # (nothing moved, or something that changes at its own slower pace, like the selection's end knob, which snaps from
    # character to character) or a frame the simulator failed to produce. Only the second is a defect, and it shows as
    # a hole in a steady 60 Hz run: two intervals of at most 20 ms on each side of it.
    window = [i for i, t in enumerate(times) if start <= t <= end]

    def steady(i):
        return 0 < i < len(times) and times[i] - times[i - 1] <= 0.020 and steps[i][1] > args.threshold

    drops, pauses = [], []
    for i in window[1:]:
        gap = times[i] - times[i - 1]
        if gap <= 0.030:
            # Under two refreshes: timestamp jitter, not a missing frame (the re-timing check below sees the rest).
            continue
        around = [steps[j][0] for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(steps)]
        jump = bool(around) and steps[i][0] > 2.0 * sorted(around)[len(around) // 2]
        if steady(i - 1) and steady(i - 2) and steady(i + 1) and steady(i + 2) and (gap <= 0.1 or jump):
            # Short holes are drops; a long one is a pause between two motions unless the picture jumps across it.
            drops.append((times[i - 1] - start, gap))
        elif gap > 0.034 and steps[i][1] > args.threshold:
            pauses.append((times[i - 1] - start, gap))
    moving = sum(1 for i in window if steps[i][1] > args.threshold)
    print("1. raw: %d frames over the cut (%d moving); %d dropped frames inside steady motion" % (len(window), moving, len(drops)))
    for at, gap in drops[:12]:
        print("   drop: %.1f ms at %.3f s of the clip" % (gap * 1000.0, at))
    for at, gap in pauses[:12]:
        print("   (pause, not a drop: %.1f ms without a change at %.3f s)" % (gap * 1000.0, at))
    if drops:
        failures.append("dropped frames")

    # 2. Output frames repeating their predecessor while the take moves at 60 Hz there (a re-timing error); repeats
    # where the content itself changed less often are listed only.
    out_steps = frame_steps(args.out, args.crop_height)
    repeats, slow = [], []
    for k in range(1, len(out_steps) - 1):
        if out_steps[k][1] <= 2.0 and out_steps[k - 1][1] > args.threshold and out_steps[k + 1][1] > args.threshold:
            raw = mapping[k]
            if steady(raw) and steady(raw + 1) and steady(raw + 2):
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

    # 3. Seam: the clip's first frame against the picture on screen when the clip would start again.
    seam_index = max([i for i, t in enumerate(times) if t <= end + 0.5 / FPS] or [0])
    seam_mean, seam_max = compare_frames(args.raw, mapping[0], seam_index, args.crop_height)
    last_mean, last_max = compare_frames(args.raw, mapping[0], mapping[-1], args.crop_height)
    print("3. seam: first frame vs the frame on screen at start + %.1f s: mean %.3f, max %.0f; first vs last frame: mean %.3f, max %.0f"
          % (args.duration, seam_mean, seam_max, last_mean, last_max))
    if seam_mean > 0.5:
        failures.append("loop seam")

    if failures:
        print("NOT OK: " + ", ".join(failures))
        return 0 if args.allow_bad else 2
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
