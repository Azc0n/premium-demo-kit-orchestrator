#!/usr/bin/env python3
"""One-command recording of the "Superfast Videos and Stories" promo clips from the real Android app.

    Tools/promo-demo/stories/record.py            # both clips
    Tools/promo-demo/stories/record.py before     # only stories-before.mp4 (slow network)
    Tools/promo-demo/stories/record.py after      # only stories-after.mp4  (fast network)

Options:
    --profile PATH     profile JSON (default: profile.json next to this script); a translated copy
                       (profile.de.json, ...) gives a localized take
    --serial SERIAL    adb device (default: emulator-5554 or $ANDROID_SERIAL)
    --no-prepare       skip regenerating the stripped thumbnails (prepare.py)
    --no-install       do not reinstall the APK from the Gradle output
    --keep-raw         keep the untrimmed scrcpy recording next to the clips

What it does for every clip: prepares the device (device-setup.sh: frozen status bar, no network,
demo system properties, profile pushed), starts the emulator's screen recorder (60 fps, native size), cold-starts the app in demo
mode, waits until the chat list is stable, plays the scenario gestures from the profile's "autopilot"
section inside the app (synthesized touches, Material 3 easing), stops the recording, trims it by motion detection, encodes it as
H.264 1280x2856 60 fps CFR and verifies it with ffprobe plus a first/last-frame comparison.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ENV_FILE = os.path.join(ROOT, "Tools/promo-demo/android-env.sh")
APK = os.path.join(ROOT, "TMessagesProj_App/build/outputs/apk/afat/debug/app.apk")
PKG = "org.telegram.messenger.beta"
ACTIVITY = "org.telegram.ui.LaunchActivity"
CLIPS_DIR = os.path.join(HERE, "clips")
FPS = 60
WIDTH, HEIGHT = 1280, 2856

CUTS = {}
BITRATE = ["10M"]
SEAM_SRC = {}
SEAM_FRAMES = {}


def grab_frame(path, frame_index):
    import numpy as np
    pre = f"setpts=N/({FPS}*TB)" if path.endswith(".mov") else f"fps={FPS}"
    data = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"{pre},select=eq(n\\,{frame_index})", "-frames:v", "1",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(data, dtype=np.uint8).reshape(HEIGHT, WIDTH, 3).astype(np.int16)
CLIPS = {
    "before": {"file": "stories-before.mp4", "network": "slow", "max_seconds": 5.0},   # seam: first frame
    "after": {"file": "stories-after.mp4", "network": "fast", "max_seconds": 10.0},    # seam: last frame
}


def load_env():
    """Source Tools/promo-demo/android-env.sh into os.environ (JAVA_HOME, ANDROID_HOME, PATH)."""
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

    def swipe(self, x1, y1, x2, y2, ms):
        self.shell("input", "swipe", str(int(x1)), str(int(y1)), str(int(x2)), str(int(y2)), str(int(ms)))

    def command(self, cmd, args=None):
        extra = []
        for k, v in (args or {}).items():
            extra += ["--ei" if isinstance(v, int) else "-e", k, str(v)]
        self.shell("am", "broadcast", "-a", "org.telegram.messenger.PROMO_DEMO", "-e", "cmd", cmd, *extra, capture=True)

    def screencap_png(self):
        return subprocess.run(["adb", "-s", self.serial, "exec-out", "screencap", "-p"], check=True,
                              capture_output=True).stdout

    def wait_for_stable_screen(self, timeout=60, settle=0.6, min_same=2):
        """Wait until consecutive screenshots are identical (the chat list has finished its first layout)."""
        last, same, t0 = None, 0, time.time()
        while time.time() - t0 < timeout:
            png = self.screencap_png()
            if png == last:
                same += 1
                if same >= min_same:
                    return True
            else:
                same = 0
            last = png
            time.sleep(settle)
        return False

    def wait_for_logcat(self, needle, timeout=60):
        t0 = time.time()
        while time.time() - t0 < timeout:
            out = self.adb("logcat", "-d", "-s", "PromoDemo", capture=True)
            if needle in out:
                return True
            time.sleep(0.5)
        return False


def start_recording(dev, path):
    """Record with the emulator's host-side recorder: the only capture that keeps the native 1280x2856
    (the emulator's software MediaCodec encoders used by scrcpy / `adb shell screenrecord` refuse that size)."""
    if os.path.exists(path):
        os.remove(path)
    out = dev.adb("emu", "screenrecord", "start", "--fps", str(FPS), "--bit-rate", BITRATE[0], "--time-limit", "600",
                  os.path.abspath(path), capture=True)
    if "OK" not in out:
        sys.exit("emulator screenrecord did not start: " + out)
    time.sleep(1.0)


def stop_recording(dev, path):
    dev.adb("emu", "screenrecord", "stop", capture=True)
    for _ in range(60):  # the recorder finishes the file asynchronously
        if os.path.exists(path) and os.path.getsize(path) > 0:
            time.sleep(1.5)
            if probe_ok(path):
                return
        time.sleep(0.5)
    sys.exit("recording file never became readable: " + path)


def probe_ok(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() != ""


def play_scenario(dev, name, steps, time_scale=1.0):
    """The app plays the scenario itself (synthesized touches with Material 3 easing); wait for its log line."""
    dev.adb("logcat", "-c")
    dev.command("scenario", {"name": name})
    end_ms = max([s.get("at", 0) for s in steps] + [0]) * time_scale
    if not dev.wait_for_logcat(f"scenario {name} finished", timeout=end_ms / 1000.0 + 15):
        raise SystemExit(f"the app never reported 'scenario {name} finished' (adb logcat -s PromoDemo)")


def check_capture(path, args, label, max_gap_ms, min_fps, enforce=True):
    """The container says 60 fps whatever happens; verify on frame content and timing (capture_check.py):
    no gap above max_gap_ms between frames while something moves, no repeated frames (two independent
    detectors), >= min_fps distinct frames per second. Fails loudly unless --allow-bad-capture."""
    import capture_check
    r = capture_check.analyze(path, max_gap_ms, min_fps)
    print(f"   {label}: {r['frames']} frames, mean {r['mean_fps']:.1f} fps, max gap during motion "
          f"{r['max_gap_ms_during_motion']:.0f} ms ({r['gaps_over_limit_during_motion']} over {max_gap_ms:.0f} ms), "
          f"repeated frames during motion {r['repeated_frames_during_motion']} (ffmpeg blackframe: {r['ffmpeg_blackframe_dups_during_motion']}, ambiguous in sub-noise motion: {r['ambiguous_frames_subtle_motion']}), "
          f"unique fps during motion {r['unique_fps_during_motion']:.1f} -> {'OK' if r['ok'] else 'NOT SMOOTH'}")
    if enforce and not r["ok"] and not args.allow_bad_capture:
        raise CaptureNotSmooth(f"{label} is not real 60 fps (see numbers above); the raw take is kept")
    return r


class CaptureNotSmooth(Exception):
    pass


def normalize_time(raw, time_scale, out, max_shift_slots=2.0, noise_max=2):
    """Speed a slow-motion take up to real time with real frames only (no interpolation, no blending).

    For every 60 fps output slot the captured frame nearest in (scaled) time is used. When that frame is
    identical to the previous output frame (the guest stalled for more than one slot), the nearest
    *distinct* captured frame within max_shift_slots of the slot is used instead (still a real frame; the
    jitter stays within max_shift_slots/60 s of real time on those isolated slots). Lossless intermediate."""
    import capture_check
    import numpy as np
    pts = capture_check.frame_pts(raw)
    small = capture_check.decoded_frames(raw)
    n = min(len(pts), len(small))
    pts, small = pts[:n], small[:n]
    slot = time_scale / FPS                      # one real-time frame, in captured (slow) seconds
    first = pts[0]
    count = int((pts[-1] - first) / slot)
    chosen, last = [], -1
    shifted = dupes = 0
    max_used = 0.0
    for k in range(count):
        target = first + k * slot
        # candidates in time order of closeness, only frames after the previous pick (output stays monotonic)
        order = [int(i) for i in np.argsort(np.abs(pts - target)) if int(i) > last and abs(pts[int(i)] - target) <= max_shift_slots * slot]
        if not order:
            chosen.append(last if last >= 0 else 0)
            dupes += 1
            continue
        pick = order[0]
        if last >= 0 and int(np.abs(small[pick].astype(np.int16) - small[last].astype(np.int16)).max()) <= noise_max:
            for cand in order[1:]:
                if int(np.abs(small[cand].astype(np.int16) - small[last].astype(np.int16)).max()) > noise_max:
                    pick = cand
                    shifted += 1
                    max_used = max(max_used, abs(pts[cand] - target) / slot)
                    break
            else:
                dupes += 1
        chosen.append(pick)
        last = pick
    print(f"   speed-up {time_scale:g}x: {count} real-time frames from {n} captured; {shifted} slots took a neighbouring "
          f"distinct frame (max shift {max_used:.2f} slot = {max_used * 1000 / FPS:.0f} ms real time), {dupes} slots had no distinct frame within +/-{max_shift_slots:g} slot")
    # stream the chosen frames (in order; a frame may repeat only when no distinct one was available)
    frame_bytes = WIDTH * HEIGHT * 3 // 2
    # passthrough: one decoded frame per captured frame, so `chosen` indexes (from frame_pts) address the
    # right pictures (ffmpeg would otherwise resample the ~46 fps capture to 60 fps by repeating frames)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", raw, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{WIDTH}x{HEIGHT}",
                            "-r", str(FPS), "-i", "-", "-c:v", "ffv1", "-pix_fmt", "yuv420p", "-video_track_timescale", str(FPS), out],
                           stdin=subprocess.PIPE)
    want = {}
    for idx in chosen:
        want.setdefault(idx, 0)
        want[idx] += 1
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
    """Per-frame mean absolute difference between consecutive frames (at FPS, downscaled, grayscale)."""
    import numpy as np
    w, h = 64, 143
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", video, "-vf", (f"setpts=N/({FPS}*TB)" if video.endswith(".mov") else f"fps={FPS}") + f",scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
        check=True, capture_output=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.int16)
    if len(frames) < 2:
        return np.zeros(len(frames))
    diff = np.abs(frames[1:] - frames[:-1]).mean(axis=(1, 2))
    return np.concatenate([[0.0], diff])


RECORDER_FADE_IN_FRAMES = int(0.7 * FPS)  # the emulator recorder fades in from black; never cut inside that


def find_cut(motion, launch_hold_frames, tail_frames, max_frames, scenario_end_frames=None, threshold=1.0, search_from_frames=0, min_quiet_frames=int(2.0 * FPS)):
    """start = first frame with motion (the first gesture) minus launch_hold.
    end = first motion + the scenario's 'end' time + tail (so sub-pixel settling after the last visible
    motion is kept), or, without an 'end' step, last visible motion + tail."""
    import numpy as np
    motion = motion.copy()
    motion[:max(RECORDER_FADE_IN_FRAMES, search_from_frames)] = 0
    # the scenario starts after the long quiet settle that follows the pin; skip everything before the end
    # of the first quiet stretch of >= min_quiet_frames (the pin itself moves pixels and must not count)
    quiet = motion <= threshold
    run = 0
    for i, q in enumerate(quiet):
        run = run + 1 if q else 0
        if run >= min_quiet_frames:
            # extend to the end of this quiet stretch
            j = i
            while j + 1 < len(quiet) and quiet[j + 1]:
                j += 1
            motion[:j + 1] = 0
            break
    moving = np.where(motion > threshold)[0]
    if len(moving) == 0:
        raise SystemExit("no motion found in the recording")
    first = int(moving[0])
    start = max(RECORDER_FADE_IN_FRAMES, first - launch_hold_frames)
    if scenario_end_frames is not None:
        end = first + scenario_end_frames + tail_frames
    else:
        end = int(moving[-1]) + tail_frames + 1
    end = min(end, len(motion), start + max_frames)
    return start, end


SEAM_FRAME = os.path.join(CLIPS_DIR, "loop-seam.mov")  # lossless copy of clip 1's first frame (exact 1/60 timebase)

# no B-frames and no rate-control lookahead: measured, x264 does not apply a one-frame "zones" QP to the
# last frame of a stream when its lookahead is on (max error 54 instead of 6), which would break the
# pixel-identical loop seam
X264_COMMON = ["-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-level", "5.1",
               "-bf", "0", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"]


def encode(raw, start_frame, end_frame, out, seam):
    """H.264 1280x2856 60 fps CFR.

    Loop seam: clip 1 starts and clip 2 ends on the same chat-list frame. The app state is verified
    identical (see the raw-frame check in the output), but every take is a separate lossy capture, so
    clip 2's last frame is replaced by the lossless copy of clip 1's first frame (loop-seam.mkv) and
    that frame is encoded in both files as an intra frame at QP 0 in a one-frame x264 zone - the same
    source picture with the same settings gives the same encoded picture, i.e. a pixel-identical loop."""
    frames = end_frame - start_frame
    # a sped-up intermediate is CFR by construction: address frames by index (no timestamp resampling)
    cfr = raw.endswith(".mov")
    pre = f"setpts=N/({FPS}*TB)" if cfr else f"fps={FPS}"
    if seam == "first":
        sh("ffmpeg", "-y", "-v", "error", "-i", raw, "-vf", f"{pre},trim=start_frame={start_frame}:end_frame={start_frame + 1},setpts=PTS-STARTPTS",
           "-frames:v", "1", "-c:v", "ffv1", "-pix_fmt", "yuv420p", "-video_track_timescale", str(FPS), SEAM_FRAME)
        seam_frame = 0
        sh("ffmpeg", "-y", "-v", "error", "-i", raw, "-vf", f"{pre},trim=start_frame={start_frame}:end_frame={end_frame},setpts=PTS-STARTPTS",
           "-frames:v", str(frames), "-fps_mode", "cfr", "-r", str(FPS), *X264_COMMON,
           "-force_key_frames", f"expr:eq(n,{seam_frame})",
           "-x264-params", f"zones={seam_frame},{seam_frame},q=0:aq-mode=0:psy-rd=0.0:rc-lookahead=0", out)
        return
    seam_frame = frames - 1
    if os.path.exists(SEAM_FRAME):
        sh("ffmpeg", "-y", "-v", "error", "-i", raw, "-i", SEAM_FRAME,
           "-filter_complex",
           f"[0:v]{pre},trim=start_frame={start_frame}:end_frame={start_frame + frames - 1},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[a];"
           f"[1:v]format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v]",
           "-map", "[v]", "-frames:v", str(frames), "-fps_mode", "cfr", "-r", str(FPS), *X264_COMMON,
           "-force_key_frames", f"expr:eq(n,{seam_frame})",
           "-x264-params", f"zones={seam_frame},{seam_frame},q=0:aq-mode=0:psy-rd=0.0:rc-lookahead=0", out)
    else:
        print("   (no loop-seam.mov from a 'before' take: encoding clip 2's own last frame)")
        sh("ffmpeg", "-y", "-v", "error", "-i", raw, "-vf", f"{pre},trim=start_frame={start_frame}:end_frame={end_frame},setpts=PTS-STARTPTS",
           "-frames:v", str(frames), "-fps_mode", "cfr", "-r", str(FPS), *X264_COMMON,
           "-force_key_frames", f"expr:eq(n,{seam_frame})",
           "-x264-params", f"zones={seam_frame},{seam_frame},q=0:aq-mode=0:psy-rd=0.0:rc-lookahead=0", out)


def raw_seam_check(raw_before, raw_after, before_start, after_end):
    """Compare the uncompressed capture frames at the seam (independent of the final encoding)."""
    import numpy as np
    w, h = WIDTH, HEIGHT
    def frame(path, t):
        data = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS}", "-ss", f"{t:.4f}", "-frames:v", "1",
                               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
        return np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3).astype(np.int16)
    d = np.abs(frame(raw_before, before_start / FPS) - frame(raw_after, (after_end - 1) / FPS))
    return float(d.mean()), int(d.max()), int((d.max(axis=2) > 8).sum())


def check_loading_motion(video, from_s, min_mean_diff, min_frame_diff, args):
    """Clip 1 must read as 'stuck loading': from from_s to the end the story area (y 400..2200) has to keep
    changing between consecutive frames (the shimmer sweep / progress pulse), never freeze into a flat
    still. Reports min / 10th percentile / median of the per-frame mean absolute difference (0..255)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{from_s:.3f}", "-i", video, "-vf", "crop=1280:1800:0:400,scale=320:450,format=gray",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    fr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 450, 320).astype(np.int16)
    d = np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2))
    p10 = float(np.percentile(d, 10))
    ok = p10 >= min_mean_diff and float(d.min()) >= min_frame_diff
    print(f"   loading motion ({from_s:.2f}s..end, story area): per-frame mean abs diff min {d.min():.3f} (limit {min_frame_diff}), p10 {p10:.3f} (limit {min_mean_diff}), median {np.median(d):.3f}, "
          f"frames below {min_mean_diff}: {int((d < min_mean_diff).sum())} of {len(d)} -> {'OK' if ok else 'LOADING UI NOT ANIMATING'}")
    if not ok and not args.allow_bad_capture:
        raise SystemExit("the loading state does not animate continuously (see numbers above)")


def check_timing(video, scenario, launch_hold, time_scale, args):
    """The clip's timeline must match the profile: every `command advance` step must be visible as a story
    switch (the viewer's header - avatar and name - changes) starting at its scheduled time, i.e. within
    [at + launchHold - 0.05 s, at + launchHold + 0.4 s] (the Material 3 emphasized transition passes its
    midpoint ~0.1 s after the call). Guards against a stretched or shifted timeline (wrong speed-up, a
    recorder that fell behind, a late gesture)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", "crop=360:90:60:170,scale=90:22,format=gray",
                          "-fps_mode", "passthrough", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 22, 90).astype(np.int16)
    ok = True
    for step in scenario:
        if step.get("type") != "command" or step.get("cmd") != "advance":
            continue
        expected = step["at"] / 1000.0 + launch_hold
        a = int(round((expected - 0.1) * FPS))
        b = int(round((expected + 0.5) * FPS))
        if b >= len(frames):
            print(f"   timing: advance at {expected:.2f}s falls outside the clip ({len(frames) / FPS:.2f}s)")
            ok = False
            continue
        total = np.abs(frames[b] - frames[a]).mean()
        if total < 6:
            print(f"   timing: no story switch visible around {expected:.2f}s (header unchanged, diff {total:.1f})")
            ok = False
            continue
        changed = [k for k in range(a, b + 1) if np.abs(frames[k] - frames[a]).mean() >= total / 2]
        measured = changed[0] / FPS
        lag = measured - expected
        flag = "" if -0.05 <= lag <= 0.4 else "  <-- OFF SCHEDULE"
        print(f"   timing: advance scheduled {expected:.2f}s, header switches at {measured:.2f}s (+{lag * 1000:.0f} ms){flag}")
        if flag:
            ok = False
    if not ok and not args.allow_bad_capture:
        raise SystemExit("story switches are not where the profile schedules them; see the timing lines above")
    return ok


def probe(path):
    out = sh("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height,r_frame_rate,nb_frames,duration", "-of", "json", path, capture=True)
    return json.loads(out)["streams"][0]


def extract_frame(video, out, last=False):
    if last:
        n = int(probe(video).get("nb_frames", 0))
        sh("ffmpeg", "-y", "-v", "error", "-i", video, "-vf", f"select=eq(n\\,{n - 1})", "-frames:v", "1", "-update", "1", out)
    else:
        sh("ffmpeg", "-y", "-v", "error", "-i", video, "-frames:v", "1", out)


def frame_diff(a, b):
    import numpy as np
    from PIL import Image
    ia = np.asarray(Image.open(a).convert("RGB")).astype(np.int16)
    ib = np.asarray(Image.open(b).convert("RGB")).astype(np.int16)
    d = np.abs(ia - ib)
    return float(d.mean()), int(d.max()), int((d.max(axis=2) > 8).sum())


def record_clip(name, args, profile, dev):
    spec = CLIPS[name]
    scenario = profile["autopilot"]["scenarios"][name]
    settle = profile["autopilot"].get("settleMs", 1500) / 1000.0
    time_scale = float(profile.get("capture", {}).get("timeScale", 1.0))
    launch_hold = profile["autopilot"].get("launchHoldMs", 250) / 1000.0
    tail_hold = profile["autopilot"].get("tailHoldMs", 400) / 1000.0
    os.makedirs(CLIPS_DIR, exist_ok=True)
    raw = os.path.join(CLIPS_DIR, f"{name}-raw.webm")
    out = os.path.join(CLIPS_DIR, spec["file"])
    profile_name = os.path.basename(os.path.dirname(args.profile)) if os.path.basename(args.profile) == "profile.json" else None

    print(f"== {name}: network={spec['network']} timeScale={time_scale:g}")
    if not args.reencode:
        sh("bash", os.path.join(HERE, "device-setup.sh"), spec["network"], profile_name or "stories",
           env=dict(os.environ, ANDROID_SERIAL=dev.serial, PKG=PKG))
    if os.path.basename(args.profile) != "profile.json" and not args.reencode:
        # translated profile: point the app at it explicitly
        dev.shell("setprop", "debug.tg.promo_demo", f"/data/user/0/{PKG}/files/promo-demo/stories/{os.path.basename(args.profile)}")
    search_from = 0.0
    for attempt in range(1, args.retries + 2):
        if args.reencode:
            if not os.path.exists(raw):
                raise SystemExit(f"--reencode needs the raw take {raw}")
            print(f"   reusing raw take: {raw}")
            if time_scale != 1.0:
                src = os.path.join(CLIPS_DIR, f"{name}-realtime.mov")
                normalize_time(raw, time_scale, src)
                check_capture(src, args, "sped-up stream (real time)", args.max_gap_ms, args.min_fps)
            else:
                src = raw
                check_capture(raw, args, "raw take", args.max_gap_ms, args.min_fps)
            break
        dev.shell("am", "force-stop", PKG)
        dev.adb("logcat", "-c")
        dev.shell("am", "start", "-W", "-n", f"{PKG}/{ACTIVITY}", "--es", "demo", "stories",
                  "--es", "demoNetwork", spec["network"], "--es", "demoScenario", name, capture=True)
        if not dev.wait_for_logcat("seeded"):
            raise SystemExit("the app did not report demo seeding; see `adb logcat -s PromoDemo`")
        if not dev.wait_for_stable_screen():
            raise SystemExit("the chat list never became stable")
        time.sleep(2.0 + 1.0 * time_scale)  # let the chat list and the stories header finish their first layout/animations
        # the recorder's start re-lays out the activity (the stories header replays its appearance
        # animation), so start it first, then pin the chat list into its launch layout once the header
        # has settled (the app answers "prepare ok" only then), and cut the clip from the first gesture
        start_recording(dev, raw)
        t_rec = time.time()
        try:
            time.sleep(2.0 + 1.0 * time_scale)
            for _ in range(60):
                dev.adb("logcat", "-c")
                dev.command("prepare")
                if dev.wait_for_logcat("prepare ok", timeout=1.5):
                    break
                time.sleep(1.0)
            else:
                raise SystemExit("the chat list never reported 'prepare ok' (adb logcat -s PromoDemo)")
            time.sleep(settle * time_scale)  # the pinned layout still settles sub-pixel; animations are time_scale slower
            dev.command("prepare")
            time.sleep(3.0 + launch_hold)
            t_scenario = time.time()
            play_scenario(dev, name, scenario, time_scale)
            time.sleep(tail_hold * time_scale + 2.0 + 1.0 * time_scale)  # margin: the cut ends tail_hold after the scenario's end step
        finally:
            stop_recording(dev, raw)
            with open(os.path.join(CLIPS_DIR, f"{name}-log.txt"), "w") as f:
                f.write(dev.adb("logcat", "-d", "-s", "PromoDemo", capture=True))
            # earliest real-time position (after speed-up) where the first gesture can be: scenario start
            # relative to the recorder start, minus the recorder's own start latency
            search_from = max(0.0, (t_scenario - t_rec - 2.0) / time_scale)
        print(f"   raw recording: {raw}")
        try:
            if time_scale != 1.0:
                # the raw take is N times slower than real time (printed for reference); the acceptance test
                # runs on the sped-up stream: every 60 fps slot must hold a distinct captured frame
                check_capture(raw, args, f"raw take ({time_scale:g}x slow motion)", args.max_gap_ms * time_scale, args.min_fps / time_scale, enforce=False)
                src = os.path.join(CLIPS_DIR, f"{name}-realtime.mov")
                normalize_time(raw, time_scale, src)
                check_capture(src, args, "sped-up stream (real time)", args.max_gap_ms, args.min_fps)
            else:
                src = raw
                check_capture(raw, args, "raw take", args.max_gap_ms, args.min_fps)
            break
        except CaptureNotSmooth as e:
            if attempt > args.retries:
                raise SystemExit(str(e))
            print(f"   take {attempt} not smooth, retrying ({e})")

    motion = motion_profile(src)
    end_steps = [s for s in scenario if s.get("type") == "end"]
    scenario_end = int(end_steps[-1]["at"] / 1000.0 * FPS) if end_steps else None
    start, end = find_cut(motion, int(launch_hold * FPS), int(tail_hold * FPS), int(spec["max_seconds"] * FPS), scenario_end,
                          search_from_frames=int(search_from * FPS))
    encode(src, start, end, out, "first" if name == "before" else "last")
    CUTS[name] = (raw, start, end)
    SEAM_SRC[name] = (src, start, end)
    if name == "before":
        SEAM_FRAMES["before"] = grab_frame(src, start)
    else:
        SEAM_FRAMES["after"] = grab_frame(src, end - 1)
    if src != raw:
        os.remove(src)  # lossless intermediate, ~1 GB; the raw take stays
    info = probe(out)
    print(f"   {out}: {info['width']}x{info['height']} @ {info['r_frame_rate']} fps, {info.get('nb_frames')} frames, {float(info['duration']):.2f}s")
    check_timing(out, scenario, launch_hold, time_scale, args)
    assert int(info["width"]) == WIDTH and int(info["height"]) == HEIGHT, "unexpected resolution"
    assert info["r_frame_rate"] == f"{FPS}/1", "unexpected frame rate"
    assert float(info["duration"]) <= spec["max_seconds"] + 0.05, "clip too long"
    extract_frame(out, os.path.join(CLIPS_DIR, f"{name}-first.png"))
    extract_frame(out, os.path.join(CLIPS_DIR, f"{name}-last.png"), last=True)
    check_capture(out, args, "delivered mp4", args.max_gap_ms, args.min_fps, enforce=False)
    lm = profile.get("capture", {}).get("loadingMotion")
    if lm and lm.get("clip") == name:
        check_loading_motion(out, lm.get("fromMs", 1400) / 1000.0, float(lm.get("minMeanDiff", 0.1)), float(lm.get("minFrameDiff", 0.02)), args)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="*")
    ap.add_argument("--profile", default=os.path.join(HERE, "profile.json"))
    ap.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "emulator-5554"))
    ap.add_argument("--no-prepare", action="store_true")
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--keep-raw", action="store_true", help="(raw takes are always kept now; accepted for compatibility)")
    ap.add_argument("--allow-bad-capture", action="store_true", help="do not fail when the capture check fails")
    ap.add_argument("--retries", type=int, default=2, help="re-record a take whose capture check fails (default 2)")
    ap.add_argument("--reencode", action="store_true", help="rebuild the clip(s) from the kept raw take(s) without recording")
    ap.add_argument("--bitrate", default="10M", help="emulator recorder bit rate (default 10M; lower = fewer recorder hitches)")
    ap.add_argument("--max-gap-ms", type=float, default=20.0)
    ap.add_argument("--min-fps", type=float, default=59.0)
    args = ap.parse_args()
    clips = args.clips or ["before", "after"]
    for c in clips:
        if c not in CLIPS:
            sys.exit(f"unknown clip {c!r}: choose from before, after")

    sys.stdout.reconfigure(line_buffering=True)
    BITRATE[0] = args.bitrate
    load_env()
    for tool in ("adb", "ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            sys.exit(f"{tool} not found on PATH (source Tools/promo-demo/android-env.sh)")
    profile = json.load(open(args.profile, encoding="utf-8"))
    dev = Device(args.serial)

    if not args.no_prepare and not args.reencode:
        sh(sys.executable, os.path.join(HERE, "prepare.py"), args.profile)
    if not args.no_install and not args.reencode:
        if not os.path.exists(APK):
            sys.exit(f"APK not found: {APK}\nbuild it: ./gradlew -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug")
        dev.adb("install", "-r", "-t", APK, capture=True)

    outputs = {}
    for name in clips:
        outputs[name] = record_clip(name, args, profile, dev)

    if "after" in outputs and "before" not in outputs and os.path.exists(SEAM_FRAME):
        SEAM_FRAMES["before"] = grab_frame(SEAM_FRAME, 0)   # first frame of the last "before" take
    if "after" in SEAM_FRAMES and "before" in SEAM_FRAMES:
        import numpy as np
        d = np.abs(SEAM_FRAMES["before"] - SEAM_FRAMES["after"])
        mean, mx, count = float(d.mean()), int(d.max()), int((d.max(axis=2) > 8).sum())
        print(f"== loop seam, app state (raw capture after.last vs before.first): mean abs diff {mean:.3f}, max {mx}, pixels >8: {count}")
        mean, mx, count = frame_diff(os.path.join(CLIPS_DIR, "after-last.png"), os.path.join(CLIPS_DIR, "before-first.png"))
        print(f"== loop seam, encoded clips (after.last vs before.first): mean abs diff {mean:.3f}, max {mx}, pixels >8: {count}")
    print("raw takes kept:", ", ".join(raw for raw, _, _ in CUTS.values()))
    print("done:", ", ".join(outputs.values()))


if __name__ == "__main__":
    main()
