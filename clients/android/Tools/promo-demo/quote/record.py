#!/usr/bin/env python3
"""One-command recording of the Android "Quote Replies, Now in Articles" clip: the real 13.1.1 app, offline demo
account, Emma's article (a rich message made from article.md), scripted with the beats of the iOS clip.

    python3 Tools/promo-demo/quote/record.py                       # English
    python3 Tools/promo-demo/quote/record.py --profile Tools/promo-demo/quote/profile.de.json

Options:
    --profile PATH     profile JSON (default: profile.json next to this script); a translated copy gives a
                       localized take (its appLanguage / languageFile), written as clips/quote-replies.<lang>.mp4
    --serial SERIAL    adb device (default $ANDROID_SERIAL, android-env.sh sets emulator-5556)
    --no-install       do not reinstall the APK from the Gradle output
    --reencode         rebuild the clip from the kept raw take without recording
    --retries N        re-record a take whose capture check fails (default 2)

What it does: device-setup.sh (frozen 10:30 status bar, no network, demo properties, profile pushed, animation
scales = capture.timeScale), cold start of the app in demo mode, Emma's chat opened at the quote (the reply header's
own navigation), an unrecorded warm-up selection, the emulator's host-side recorder (1280x2856, the only capture that
keeps the native size), the scenario played by the app itself (PromoDemoAutopilot: real touch events on named points),
then: the slow-motion take is sped up to real time with real frames only (nearest captured frame per 60 fps slot, no
interpolation), cut so the selection appears at launchHoldMs and the clip is clipMs long, the last frame checked
against the first (loop seam) and encoded as the same lossless picture, H.264 1280x2856 60 fps CFR, plus the top
1280x1900 (the iOS clip's 402x597 pt proportions, the composer on the crop line), verified on frame content and
timestamps.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Tools/promo-demo/stories"))   # capture_check.py, shared with the stories clips
import capture_check  # noqa: E402

ENV_FILE = os.path.join(ROOT, "Tools/promo-demo/android-env.sh")
APK = os.path.join(ROOT, "TMessagesProj_App/build/outputs/apk/afat/debug/app.apk")
PKG = "org.telegram.messenger.beta"
ACTIVITY = "org.telegram.ui.LaunchActivity"
CLIPS_DIR = os.path.join(HERE, "clips")
FPS = 60
WIDTH, HEIGHT = 1280, 2856
SCENARIO = "quote"
NAME = "quote-replies"
RECORDER_FADE_IN_FRAMES = int(0.7 * FPS)   # the emulator recorder fades in from black
# no B-frames, no lookahead: the one-frame QP-0 zones must apply to the seam frames (see the stories record.py)
X264_COMMON = ["-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-level", "5.1",
               "-bf", "0", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"]


def load_env():
    out = subprocess.check_output(["bash", "-c", f"source '{ENV_FILE}' && env -0"])
    for item in out.split(b"\0"):
        if b"=" in item:
            k, v = item.split(b"=", 1)
            os.environ[k.decode()] = v.decode()


def sh(*args, check=True, capture=False, **kw):
    if capture:
        return subprocess.run(args, check=check, capture_output=True, text=True, **kw).stdout
    return subprocess.run(args, check=check, **kw)


class Device:
    def __init__(self, serial):
        self.serial = serial

    def adb(self, *args, capture=False, check=True):
        return sh("adb", "-s", self.serial, *args, capture=capture, check=check)

    def shell(self, *args, capture=False, check=True):
        return self.adb("shell", *args, capture=capture, check=check)

    def command(self, cmd, args=None):
        extra = []
        for k, v in (args or {}).items():
            extra += ["--ei" if isinstance(v, int) else "-e", k, str(v)]
        self.shell("am", "broadcast", "-a", "org.telegram.messenger.PROMO_DEMO", "-e", "cmd", cmd, *extra, capture=True)

    def screencap(self):
        return subprocess.run(["adb", "-s", self.serial, "exec-out", "screencap", "-p"], check=True, capture_output=True).stdout

    def wait_for_stable_screen(self, timeout=60, settle=0.6, min_same=2):
        last, same, t0 = None, 0, time.time()
        while time.time() - t0 < timeout:
            png = self.screencap()
            same = same + 1 if png == last else 0
            if same >= min_same:
                return True
            last = png
            time.sleep(settle)
        return False

    def wait_for_logcat(self, needle, timeout=60):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if needle in self.adb("logcat", "-d", "-s", "PromoDemo", capture=True):
                return True
            time.sleep(0.5)
        return False


def start_recording(dev, path, bitrate):
    if os.path.exists(path):
        os.remove(path)
    out = dev.adb("emu", "screenrecord", "start", "--fps", str(FPS), "--bit-rate", bitrate, "--time-limit", "900",
                  os.path.abspath(path), capture=True)
    if "OK" not in out:
        sys.exit("emulator screenrecord did not start: " + out)


def stop_recording(dev, path):
    dev.adb("emu", "screenrecord", "stop", capture=True)
    for _ in range(120):   # the recorder finishes the file asynchronously
        if os.path.exists(path) and os.path.getsize(path) > 0:
            time.sleep(1.5)
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width", "-of", "csv=p=0", path], capture_output=True, text=True)
            if r.returncode == 0 and r.stdout.strip():
                return
        time.sleep(0.5)
    sys.exit("recording file never became readable: " + path)


class CaptureNotSmooth(Exception):
    pass


def repeats_vs_raw(path, raw, time_scale, offset, noise_max=2, clear_motion=16, min_pause_frames=4):
    """The repeated frames of a sped-up stream (capture_check's rule: identical to the previous frame, in a run shorter
    than min_pause_frames between clear motion), each looked up in the raw take: a capture gap when the emulator
    delivered no frame for longer than a slot there (a dropped frame), the app holding still when the raw capture kept
    running and the picture did not change (e.g. the selection checkbox's own pause before its check mark).
    offset: the stream's first frame as a frame of the sped-up stream (the cut's start)."""
    import numpy as np
    frames = capture_check.decoded_frames(path)
    md = np.array([int(np.abs(frames[i + 1].astype(np.int16) - frames[i].astype(np.int16)).max()) for i in range(len(frames) - 1)])
    identical, clear = md <= noise_max, md >= clear_motion
    flagged = []
    for start, length in capture_check.runs(identical):
        if length < min_pause_frames:
            before = clear[max(0, start - 3):start].any() if start > 0 else False
            after = clear[start + length:start + length + 3].any()
            if before and after:
                flagged += list(range(start, start + length))
    pts = np.array(capture_check.frame_pts(raw))
    slot = time_scale / FPS
    holds, gaps = [], []
    for i in flagged:
        t0 = pts[0] + (offset + i) * slot
        a, b = np.searchsorted(pts, t0 - slot), np.searchsorted(pts, t0 + 2 * slot)
        window = pts[max(0, a - 1):min(len(pts), b + 1)]
        (holds if len(window) > 2 and np.diff(window).max() <= slot / 2 else gaps).append(i)
    return holds, gaps


def luma_holds(path, width, height, low=20.0, high=100.0):
    """Holds in motion as measured on the delivered picture alone: frames whose mean luma difference to the previous
    frame (x1000) is below `low` while the frames before and after it change by more than `high` (a near-repeat
    inside a motion, e.g. a change shown a slot early and then held). Returns the frame numbers."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
    y = np.frombuffer(raw, dtype=np.uint8).reshape(-1, height, width).astype(np.int16)
    d = np.array([np.abs(y[i] - y[i - 1]).mean() * 1000 for i in range(1, len(y))])
    return [k + 1 for k in range(1, len(d) - 1) if d[k] < low and d[k - 1] > high and d[k + 1] > high]


def check_capture(path, args, label, max_gap_ms, min_fps, enforce=True, raw=None, time_scale=1.0, offset=0):
    """The container says 60 fps whatever happens: frame timestamps and decoded-frame uniqueness decide. With the raw
    take, a repeated frame where the app held still (the raw capture kept running) is not a dropped frame."""
    r = capture_check.analyze(path, max_gap_ms, min_fps)
    holds, gaps = repeats_vs_raw(path, raw, time_scale, offset) if raw else ([], [])
    ok = r["ok"]
    note = ""
    if raw and r["repeated_frames_during_motion"]:
        note = (f"; in the raw take: {len(gaps)} capture gaps, {len(holds)} the app holding still"
                + (f" (at {', '.join(f'{(k + 1) / FPS:.2f}' for k in holds)} s of this stream)" if holds else ""))
        ok = (not gaps and r["max_gap_ms_during_motion"] <= max_gap_ms
              and r["repeated_frames_during_motion"] <= len(holds)
              and r["ffmpeg_blackframe_dups_during_motion"] <= len(holds))
    print(f"   {label}: {r['frames']} frames, mean {r['mean_fps']:.1f} fps, max gap during motion {r['max_gap_ms_during_motion']:.0f} ms "
          f"({r['gaps_over_limit_during_motion']} over {max_gap_ms:.0f} ms), repeated frames during motion {r['repeated_frames_during_motion']} "
          f"(ffmpeg blackframe {r['ffmpeg_blackframe_dups_during_motion']}, ambiguous sub-noise {r['ambiguous_frames_subtle_motion']}{note}), "
          f"distinct fps during motion {r['unique_fps_during_motion']:.1f} -> {'OK' if ok else 'NOT SMOOTH'}")
    if enforce and not ok and not args.allow_bad_capture:
        raise CaptureNotSmooth(f"{label} is not real 60 fps (numbers above); the raw take is kept")
    return r


def normalize_time(raw, time_scale, out, max_shift_slots=2.0, noise_max=2):
    """Speed the slow-motion take up to real time with real frames only: per 60 fps slot the captured frame nearest
    in (scaled) time (within max_shift_slots when the capture has a gap). When it equals the previous output frame while
    the picture is moving (the guest stalled on a frame), the nearest distinct frame within one slot stands in. Not when
    the picture was still before: the first change of a motion (Send, a tap) stays in its own slot; a later frame
    pulled in early would show the change too soon and leave a hold right after it. Lossless FFV1 in a MOV with a 1/60
    timebase (frames are addressed by index later)."""
    import numpy as np
    pts = capture_check.frame_pts(raw)
    small = capture_check.decoded_frames(raw)
    n = min(len(pts), len(small))
    pts, small = pts[:n], small[:n]
    slot = time_scale / FPS
    first = pts[0]
    count = int((pts[-1] - first) / slot)
    def same(i, j):
        return int(np.abs(small[i].astype(np.int16) - small[j].astype(np.int16)).max()) <= noise_max

    chosen, last, before, shifted, dupes, max_used = [], -1, -1, 0, 0, 0.0
    lo = 0
    for k in range(count):
        target = first + k * slot
        while lo < n - 1 and pts[lo] < target - max_shift_slots * slot:
            lo += 1
        cand = [i for i in range(lo, min(n, lo + 64)) if i > last and abs(pts[i] - target) <= max_shift_slots * slot]
        cand.sort(key=lambda i: abs(pts[i] - target))
        if not cand:
            chosen.append(last if last >= 0 else 0)
            dupes += 1
            continue
        pick = cand[0]
        if last >= 0 and same(pick, last) and before >= 0 and not same(last, before):
            for c in cand[1:]:
                if abs(pts[c] - target) <= slot and not same(c, last):
                    pick = c
                    shifted += 1
                    max_used = max(max_used, abs(pts[c] - target) / slot)
                    break
            else:
                dupes += 1
        chosen.append(pick)
        before, last = last, pick
    print(f"   speed-up {time_scale:g}x: {count} real-time frames from {n} captured; {shifted} slots took a neighbouring distinct frame "
          f"in motion (max shift {max_used:.2f} slot = {max_used * 1000 / FPS:.0f} ms), {dupes} slots kept the picture right after a change "
          f"(a motion's end or a stall: the checks below tell)")
    frame_bytes = WIDTH * HEIGHT * 3 // 2
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", raw, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
                            "-c:v", "ffv1", "-pix_fmt", "yuv420p", "-video_track_timescale", str(FPS), out], stdin=subprocess.PIPE)
    want = {}
    for idx in chosen:
        want[idx] = want.get(idx, 0) + 1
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


def motion_profile(video):
    """Mean absolute difference between consecutive frames (downscaled grayscale), per frame of a 60 fps CFR stream."""
    import numpy as np
    w, h = 64, 143
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"setpts=N/({FPS}*TB),scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         check=True, capture_output=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.int16)
    diff = np.abs(frames[1:] - frames[:-1]).mean(axis=(1, 2))
    return np.concatenate([[0.0], diff])


def grab(video, index):
    import numpy as np
    data = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"setpts=N/({FPS}*TB),select=eq(n\\,{index})", "-frames:v", "1",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(data, dtype=np.uint8).reshape(HEIGHT, WIDTH, 3).astype(np.int16)


def find_start(motion, search_from, launch_hold, threshold=0.6):
    """The first frame that moves after search_from (the selection appearing under the held finger) minus launch_hold frames."""
    import numpy as np
    m = motion.copy()
    m[:max(RECORDER_FADE_IN_FRAMES, search_from)] = 0
    moving = np.where(m > threshold)[0]
    if len(moving) == 0:
        raise SystemExit("no motion found after the scenario start")
    first = int(moving[0])
    if first - launch_hold < RECORDER_FADE_IN_FRAMES:
        raise SystemExit(f"not enough still frames before the first motion ({first})")
    return first - launch_hold, first


def encode(src, start, frames, out, seam_ok, crop=None):
    """H.264 1280x2856 60 fps CFR. The clip loops onto itself: when the app state at the end matches the first frame
    (checked on the lossless stream), the last frame is the first frame's picture. One x264 stream does not encode the
    same picture identically at its start and its end (measured: max 6 levels in luma at QP 0, intra), but a fresh
    encoder's first frame is deterministic: the clip without its last frame and the seam frame alone are encoded with
    the same settings (each starting with an IDR at QP 0) and joined without re-encoding, so the decoded last frame is
    bit-identical to the first."""
    x264 = [*X264_COMMON, "-force_key_frames", "expr:eq(n,0)", "-x264-params", "zones=0,0,q=0:aq-mode=0:psy-rd=0.0:rc-lookahead=0",
            "-video_track_timescale", "15360"]
    cropf = f",crop={crop[0]}:{crop[1]}:0:0" if crop else ""
    if not seam_ok:
        sh("ffmpeg", "-y", "-v", "error", "-i", src, "-vf", f"setpts=N/({FPS}*TB),trim=start_frame={start}:end_frame={start + frames},setpts=PTS-STARTPTS{cropf}",
           "-frames:v", str(frames), "-fps_mode", "cfr", "-r", str(FPS), *x264, out)
        return
    body, seam, joined = out + ".body.mp4", out + ".seam.mp4", out + ".concat.txt"
    sh("ffmpeg", "-y", "-v", "error", "-i", src, "-vf", f"setpts=N/({FPS}*TB),trim=start_frame={start}:end_frame={start + frames - 1},setpts=PTS-STARTPTS{cropf}",
       "-frames:v", str(frames - 1), "-fps_mode", "cfr", "-r", str(FPS), *x264, body)
    sh("ffmpeg", "-y", "-v", "error", "-i", src, "-vf", f"setpts=N/({FPS}*TB),trim=start_frame={start}:end_frame={start + 1},setpts=PTS-STARTPTS{cropf}",
       "-frames:v", "1", "-fps_mode", "cfr", "-r", str(FPS), *x264, seam)
    with open(joined, "w") as f:
        f.write(f"file '{body}'\nfile '{seam}'\n")
    sh("ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", joined, "-c", "copy", "-movflags", "+faststart", out)
    for p in (body, seam, joined):
        os.remove(p)


def check_beats(video, scenario, launch_hold_s, time_scale, log_path, args):
    """The beats' timing. In the app: every scripted touch ran and resolved its point (the autopilot logs
    "step <type> at +<real ms>ms (profile <ms>ms x<scale>)" and "tap|press|drag <target> at|from x,y"); the lag behind
    the schedule is printed in clip time. In the clip: the timeline is not stretched - the cut puts the selection's
    first changed frame at launchHold, and the last beat (the reply header's tap) must start the chat's scroll within
    0.1 s of its scheduled clip time (a frame-to-frame jump of the picture, far above the idle motion)."""
    import re
    import numpy as np
    log = open(log_path, encoding="utf-8").read()
    steps = [(m.group(1), int(m.group(2)), int(m.group(3))) for m in re.finditer(r"step (\w+) at \+(\d+)ms \(profile (\d+)ms", log)]
    touches = re.findall(r"(?:tap|press|drag) (\S+) (?:at|from) -?\d+,-?\d+", log)
    beats = [s for s in scenario if s.get("type") in ("tap", "press", "drag")]
    ran = [(t, real, at) for t, real, at in steps if t in ("tap", "press", "drag")]
    ok = len(ran) == len(beats) and len(touches) == len(beats)
    lags = [(real - at * time_scale) / time_scale for _, real, at in ran]
    print(f"   beats in the app: {len(ran)}/{len(beats)} ran, {len(touches)} resolved their control; "
          f"lag behind the schedule max {max(lags, default=0):.0f} ms, mean {np.mean(lags) if lags else 0:.1f} ms (clip time)")
    for (t, real, at), target in zip(ran, touches):
        lag = (real - at * time_scale) / time_scale
        if lag > 20:
            print(f"      {at / 1000.0 + launch_hold_s:6.2f}s {target}: {lag:.0f} ms late")
    w, h = WIDTH // 4, HEIGHT // 4
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"scale={w}:{h},format=gray", "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
                         check=True, capture_output=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.int16)
    diff = np.concatenate([[0.0], np.abs(frames[1:] - frames[:-1]).mean(axis=(1, 2))])
    # the close fires on the touch-up: its down time plus the hold (real ms, so demo time = hold / time scale)
    last = (beats[-1]["at"] + beats[-1].get("durationMs", 0) / time_scale) / 1000.0 + launch_hold_s
    a, b = int(round((last - 0.3) * FPS)), int(round((last + 0.4) * FPS))
    base = float(np.median(diff[a:int(round((last - 0.05) * FPS))]))
    jumps = [k for k in range(int(round((last - 0.05) * FPS)), min(b, len(diff))) if diff[k] > base + 2.0]
    if jumps:
        lag = jumps[0] / FPS - last
        print(f"   clip timeline: last beat ({beats[-1].get('target')}) scheduled {last:.2f}s, transition from {jumps[0] / FPS:.2f}s ({lag * 1000:+.0f} ms)")
        ok = ok and abs(lag) <= 0.1 + 1e-6
    else:
        print(f"   clip timeline: no transition found after the last beat ({beats[-1].get('target')}) at {last:.2f}s")
        ok = False
    if not ok and not args.allow_bad_capture:
        raise SystemExit("the beats did not run as scheduled (see above)")


def check_geometry(log_path, args):
    """The loop in the app: the article's frame on screen at the take's start and after the closing navigation."""
    import re
    log = open(log_path, encoding="utf-8").read()
    t0 = re.search(r"geometry t0: (.*)", log)
    end = re.search(r"geometry end: (.*)", log)
    print(f"   geometry: t0 {t0.group(1) if t0 else '?'} | end {end.group(1) if end else '?'}")
    if (not t0 or not end or t0.group(1) != end.group(1)) and not args.allow_bad_capture:
        raise SystemExit("the article is not where it started (see the geometry above)")


def probe(path):
    out = sh("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration",
             "-of", "json", path, capture=True)
    return json.loads(out)["streams"][0]


def extract_frame(video, out, index):
    sh("ffmpeg", "-y", "-v", "error", "-i", video, "-vf", f"select=eq(n\\,{index})", "-frames:v", "1", "-update", "1", out)


def png_diff(a, b):
    import numpy as np
    from PIL import Image
    ia = np.asarray(Image.open(a).convert("RGB")).astype(np.int16)
    ib = np.asarray(Image.open(b).convert("RGB")).astype(np.int16)
    d = np.abs(ia - ib)
    return float(d.mean()), int(d.max()), int((d.max(axis=2) > 8).sum())


def record(args, profile, dev):
    import numpy as np
    pilot = profile["autopilot"]
    scenario = pilot["scenarios"][SCENARIO]
    time_scale = float(profile.get("capture", {}).get("timeScale", 1.0))
    launch_hold = int(round(pilot.get("launchHoldMs", 667) / 1000.0 * FPS))
    frames = int(round(pilot.get("clipMs", 8000) / 1000.0 * FPS))
    settle = pilot.get("settleMs", 2500) / 1000.0
    useful = int(profile.get("quote", {}).get("usefulHeight", 0))
    lang = os.path.splitext(os.path.basename(args.profile))[0].split(".", 1)
    suffix = "" if len(lang) == 1 else "." + lang[1]
    os.makedirs(CLIPS_DIR, exist_ok=True)
    raw = os.path.join(CLIPS_DIR, f"{NAME}{suffix}-raw.webm")
    out = os.path.join(CLIPS_DIR, f"{NAME}{suffix}.mp4")
    cropped = os.path.join(CLIPS_DIR, f"{NAME}{suffix}-{WIDTH}x{useful}.mp4") if useful else None
    src = os.path.join(CLIPS_DIR, f"{NAME}{suffix}-realtime.mov")
    log_path = os.path.join(CLIPS_DIR, f"{NAME}{suffix}-log.txt")
    print(f"== {NAME}{suffix}: timeScale={time_scale:g}, clip {frames} frames, selection at frame {launch_hold}")
    search_from = 0
    for attempt in range(1, args.retries + 2):
        if args.reencode:
            if not os.path.exists(raw):
                raise SystemExit(f"--reencode needs the raw take {raw}")
            print(f"   reusing raw take: {raw}")
            search_from = int(float(open(raw + ".search_from").read()) * FPS) if os.path.exists(raw + ".search_from") else 0
            normalize_time(raw, time_scale, src)
            check_capture(src, args, "sped-up stream (real time)", args.max_gap_ms, args.min_fps, raw=raw, time_scale=time_scale)
            break
        sh("bash", os.path.join(ROOT, "Tools/promo-demo/device-setup.sh"), HERE, "fast",
           env=dict(os.environ, ANDROID_SERIAL=dev.serial, PKG=PKG, PROFILE_JSON=os.path.basename(args.profile)))
        if os.path.basename(args.profile) != "profile.json":
            dev.shell("setprop", "debug.tg.promo_demo", f"/data/user/0/{PKG}/files/promo-demo/{os.path.basename(HERE)}/{os.path.basename(args.profile)}")
        dev.shell("am", "force-stop", PKG)
        dev.adb("logcat", "-c")
        dev.shell("am", "start", "-W", "-n", f"{PKG}/{ACTIVITY}", "--es", "demo", os.path.basename(HERE), capture=True)
        if not dev.wait_for_logcat("seeded"):
            raise SystemExit("the app did not report demo seeding; see `adb logcat -s PromoDemo`")
        time.sleep(2.0 + 0.4 * time_scale)  # the chat list's first layout
        # the chat, at the quote: the reply header's own navigation (the clip ends with it, so the loop closes)
        dev.command("openChat", {"name": profile["quote"]["chat"]})
        if not dev.wait_for_logcat("quote: chat open", timeout=30):
            raise SystemExit("the chat did not open at the quote (adb logcat -s PromoDemo)")
        time.sleep(1.0 + (profile["quote"].get("highlightMs", 2500) + 1500) / 1000.0 * time_scale)  # the navigation's highlight fades
        warmup = pilot["scenarios"].get("warmup")
        if warmup:
            # a selection once made and cleared, unrecorded: the take's selection, toolbar and magnifier are not the first
            dev.adb("logcat", "-c")
            dev.command("scenario", {"name": "warmup"})
            if not dev.wait_for_logcat("scenario warmup finished", timeout=max(s.get("at", 0) for s in warmup) * time_scale / 1000.0 + 30):
                raise SystemExit("the warm-up scenario did not finish (adb logcat -s PromoDemo)")
            time.sleep(1.0 + 0.6 * time_scale)
        if not dev.wait_for_stable_screen():
            raise SystemExit("the start screen never became still")
        time.sleep(1.0)
        # the device clock back at the profile's time: the sent reply reads it (the status bar is frozen anyway)
        clock = profile.get("clock", {})
        t = time.strptime(f"{clock.get('date', '2026-10-27')} {clock.get('time', '10:30 PM')}", "%Y-%m-%d %I:%M %p")
        dev.shell("date", time.strftime("%m%d%H%M%Y.%S", t), capture=True, check=False)
        start_recording(dev, raw, args.bitrate)
        t_rec = time.time()
        try:
            # the recorder's start re-lays out the activity; then a long still stretch before the first beat
            time.sleep(3.0 + settle * time_scale / 2)
            dev.adb("logcat", "-c")
            t_scenario = time.time()
            dev.command("scenario", {"name": SCENARIO})
            end_ms = max(s.get("at", 0) for s in scenario) * time_scale
            if not dev.wait_for_logcat(f"scenario {SCENARIO} finished", timeout=end_ms / 1000.0 + 60):
                raise SystemExit(f"the app never reported 'scenario {SCENARIO} finished' (adb logcat -s PromoDemo)")
            time.sleep(2.0 + 0.5 * time_scale)
        finally:
            stop_recording(dev, raw)
            take_log = dev.adb("logcat", "-d", "-s", "PromoDemo", capture=True)
            with open(log_path, "w") as f:
                f.write(take_log)
        missing = sorted(set(re.findall(r"(?:tap|press|drag) (?:target|points) not found: (\S+)", take_log)))
        if missing:
            raise SystemExit(f"scripted points were not on screen: {', '.join(missing)} (see {log_path})")
        # the scenario's first event (the press) cannot be earlier than this, in real-time seconds of the sped-up stream
        search_from_s = max(0.0, (t_scenario - t_rec - 1.5) / time_scale)
        with open(raw + ".search_from", "w") as f:
            f.write(f"{search_from_s:.3f}")
        search_from = int(search_from_s * FPS)
        print(f"   raw take: {raw}")
        try:
            check_capture(raw, args, f"raw take ({time_scale:g}x slow motion)", args.max_gap_ms * time_scale, args.min_fps / time_scale, enforce=False)
            normalize_time(raw, time_scale, src)
            check_capture(src, args, "sped-up stream (real time)", args.max_gap_ms, args.min_fps, raw=raw, time_scale=time_scale)
            break
        except CaptureNotSmooth as e:
            if attempt > args.retries:
                raise SystemExit(str(e))
            print(f"   take {attempt} not smooth, retrying ({e})")

    motion = motion_profile(src)
    start, first = find_start(motion, search_from, launch_hold)
    if start + frames > len(motion):
        raise SystemExit(f"the take ends {start + frames - len(motion)} frames too early for a {frames}-frame clip")
    tail = motion[start + frames - int(0.4 * FPS):start + frames]
    print(f"   cut: frames {start}..{start + frames - 1} of the sped-up stream (first motion at {first}); motion in the last 0.4 s: max {tail.max():.3f}")
    a, b = grab(src, start), grab(src, start + frames - 1)
    d = np.abs(a - b)
    seam_px = int((d.max(axis=2) > 8).sum())
    print(f"== loop seam, app state (lossless sped-up stream, last vs first): mean abs diff {d.mean():.3f}, max {int(d.max())}, pixels > 8: {seam_px}")
    # the app must be back in its first state (capture noise only); then the last frame is the first frame's picture
    seam_ok = seam_px <= 200 and tail.max() < 0.15
    if not seam_ok:
        print("   the last frame is NOT the launch state (see the numbers above): the clip's own last frame is encoded, the loop jumps")
        if not args.allow_bad_capture:
            raise SystemExit("loop seam: the app did not come back to its first frame")
    encode(src, start, frames, out, seam_ok)
    if cropped:
        encode(src, start, frames, cropped, seam_ok, crop=(WIDTH, useful))
    if not args.keep_intermediate:
        os.remove(src)
    for path, height in ((out, HEIGHT), (cropped, useful)):
        if not path:
            continue
        info = probe(path)
        print(f"   {path}: {info['width']}x{info['height']} @ {info['r_frame_rate']} fps, {info.get('nb_frames')} frames, {float(info['duration']):.2f}s")
        assert int(info["width"]) == WIDTH and int(info["height"]) == height, "unexpected resolution"
        assert info["r_frame_rate"] == f"{FPS}/1", "unexpected frame rate"
        assert int(info.get("nb_frames", 0)) == frames, "unexpected frame count"
    first_png = os.path.join(CLIPS_DIR, f"{NAME}{suffix}-first.png")
    last_png = os.path.join(CLIPS_DIR, f"{NAME}{suffix}-last.png")
    extract_frame(out, first_png, 0)
    extract_frame(out, last_png, frames - 1)
    mean, mx, count = png_diff(first_png, last_png)
    print(f"== loop seam, delivered clip (last vs first frame): mean abs diff {mean:.3f}, max {mx}, pixels > 8: {count}")
    check_capture(out, args, "delivered mp4", args.max_gap_ms, args.min_fps, enforce=False, raw=raw, time_scale=time_scale, offset=start)
    if cropped:
        check_capture(cropped, args, f"delivered {WIDTH}x{useful} mp4", args.max_gap_ms, args.min_fps, enforce=False, raw=raw, time_scale=time_scale, offset=start)
    # the cut puts the scenario's start at the clip's first frame (the selection appears at launchHoldMs, 0.08 s
    # after the first press's scheduled time), so a beat's clip time is its scenario time
    holds = {os.path.basename(p): luma_holds(p, WIDTH, h) for p, h in ((out, HEIGHT), (cropped, useful)) if p}
    print(f"   holds in motion (per-frame mean luma difference x1000 < 20 between frames > 100): "
          + ", ".join(f"{name}: {len(v)}{' at frames ' + str(v) if v else ''}" for name, v in holds.items()))
    if any(holds.values()) and not args.allow_bad_capture:
        raise SystemExit("a frame holds inside a motion (see above)")
    check_beats(out, scenario, 0.0, time_scale, log_path, args)
    check_geometry(log_path, args)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", default=os.path.join(HERE, "profile.json"))
    ap.add_argument("--serial", default=None)
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--reencode", action="store_true", help="rebuild the clip from the kept raw take")
    ap.add_argument("--keep-intermediate", action="store_true", help="keep the lossless sped-up stream (~1-2 GB)")
    ap.add_argument("--allow-bad-capture", action="store_true")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--bitrate", default="10M")
    ap.add_argument("--max-gap-ms", type=float, default=20.0)
    ap.add_argument("--min-fps", type=float, default=59.0)
    args = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)
    load_env()
    for tool in ("adb", "ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            sys.exit(f"{tool} not found on PATH (source Tools/promo-demo/android-env.sh)")
    args.profile = os.path.abspath(args.profile)
    if os.path.dirname(args.profile) != HERE:
        sys.exit("the profile must live in Tools/promo-demo/quote (it is pushed with its assets)")
    profile = json.load(open(args.profile, encoding="utf-8"))
    dev = Device(args.serial or os.environ.get("ANDROID_SERIAL", "emulator-5556"))
    if not args.no_install and not args.reencode:
        if not os.path.exists(APK):
            sys.exit(f"APK not found: {APK}\nbuild it: ./gradlew -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug")
        dev.adb("install", "-r", "-t", APK, capture=True)
    out = record(args, profile, dev)
    print("done:", out)


if __name__ == "__main__":
    main()
