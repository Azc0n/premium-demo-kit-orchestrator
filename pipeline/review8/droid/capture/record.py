#!/usr/bin/env python3
"""One-command Android take of a Premium paywall clip from its platform-neutral script (pipeline/docs/script-schema.md).

    .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py <clip dir> [--profile profile.android.json] [--lang en]

<clip dir> is pipeline/clips/<feature>/ with the profile (seed data), script.json and the assets it references. The
whole folder is pushed to the emulator (README*.md, scripts, out/ stay home) and the app reads it by its name.

What it does: device-setup.sh for the clip folder (status bar 10:30 with only Wi-Fi and battery, Wi-Fi/data off, the
profile's clock, animation scales = capture.timeScale), a cold start of the app in demo mode, the script's "prepare"
stage inside the app (the start screen, an unrecorded warm-up of every beat, the reset to the exact start), the status
bar checked on two screenshots, the clock set again, the emulator's host-side recorder (the only capture that keeps the
native 1206x2622), the "go" stage (a black flash = the time anchor, "positioned", the lead, the beats, "done"),
autopilot.log and taps.json pulled, the slow-motion take sped up with real frames only (takes.py normalize: one captured
frame per 60 fps slot, never interpolated) into a constant 60 fps 1206x2622 intermediate whose frame 0 is positioned +
lead, the scheduled-vs-actual table, the smoothness checks (capture gaps, repeated frames against the raw take, holds in
motion), a labelled contact sheet, and then pipeline/tools/finish_clip.py (finish + verify) when it exists.

Options:
    --profile NAME       profile file in the clip dir (default profile.android.<lang>.json if it exists, else profile.android.json)
    --lang xx            language suffix of the outputs (default: the script's "language", else en)
    --serial SERIAL      adb device (default $ANDROID_SERIAL, else emulator-5560)
    --no-install         keep the installed APK
    --retries N          re-take when the capture is not smooth or a beat is late (default 2)
    --max-late-frames N  a beat's actual time may differ from its schedule by this many frames (default 2)
    --seam force|check|none, --allow-seam   passed on to finish_clip.py (default force)
    --reencode           redo the speed-up, checks and finishing from the kept raw take
    --skip-finish        stop after the intermediate and the checks
    --max-load L         wait until the Mac's 1-minute load is below L before a take (default 15)

Outputs, in <clip dir>/out/ with the name <feature>.android.<lang>: .raw.webm (the slow-motion take), .cut.mov (the
60 fps intermediate, lossless), .log (autopilot.log + the app's logcat), .taps.json, .sheet.png (every 15th frame of
the intermediate, labelled), .take.json (the take's anchors), and .mp4 from finish_clip.py.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = '@PROJECT@/tmessages-beta-private/Tools/promo-demo/paywall'
TOOLS = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(TOOLS, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "stories"))
import takes  # noqa: E402  the speed-up (joint choice of captured frames), holds test
import capture_check  # noqa: E402

PIPELINE = os.environ.get("PAYWALL_PIPELINE", "@PROJECT@/pipeline")
FINISH = os.path.join(PIPELINE, "tools", "finish_clip.py")
ENV_FILE = os.path.join(TOOLS, "android-env.sh")
DEVICE_SETUP = os.path.join(TOOLS, "device-setup.sh")
APK = os.path.join(ROOT, "TMessagesProj_App/build/outputs/apk/afat/debug/app.apk")
PKG = "org.telegram.messenger.beta"
ACTIVITY = "org.telegram.ui.LaunchActivity"
FPS = 60
DEFAULT_SERIAL = "emulator-5560"
STATUS_BAR_PX = 100   # the top strip of a 1206x2622 frame that holds the status bar
NAV_BAR_PX = 100      # the bottom strip with the gesture-navigation pill (light on a dark theme: it survives the black flash)


def load_env():
    serial = os.environ.get("ANDROID_SERIAL")
    out = subprocess.check_output(["bash", "-c", f"source '{ENV_FILE}' && env -0"], env=dict(os.environ, ANDROID_SERIAL=serial or DEFAULT_SERIAL))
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

    def wait_for_stable_screen(self, timeout=60, settle=0.6, min_same=2, max_pixels=0):
        """Three screenshots in a row identical. max_pixels > 0 (script "stableMaxPixels"): consecutive shots may differ in
        up to that many pixels (by > 8 levels) — a start screen with a sticker that never rests (greeting_message's dino)."""
        last, same, t0 = None, 0, time.time()
        while time.time() - t0 < timeout:
            png = self.screencap()
            if max_pixels > 0 and last is not None and png != last:
                import io
                import numpy as np
                from PIL import Image
                a = np.asarray(Image.open(io.BytesIO(png)).convert("L"), dtype=np.int16)
                b = np.asarray(Image.open(io.BytesIO(last)).convert("L"), dtype=np.int16)
                changed = int((np.abs(a - b) > 8).sum()) if a.shape == b.shape else a.size
                same = same + 1 if changed <= max_pixels else 0
            else:
                same = same + 1 if png == last else 0
            if same >= min_same:
                return True
            last = png
            time.sleep(settle)
        return False

    def logcat(self):
        return self.adb("logcat", "-d", "-s", "PromoDemo", capture=True)

    def wait_for_logcat(self, needle, timeout=60, poll=0.4):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if needle in self.logcat():
                return True
            time.sleep(poll)
        return False

    def read_app_file(self, rel):
        r = subprocess.run(["adb", "-s", self.serial, "exec-out", "run-as", PKG, "cat", rel], capture_output=True)
        return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else None


# ---------------------------------------------------------------- the app's log

def script_lines(text):
    """The JSON lines the script runner logs (from autopilot.log, or logcat's 'script {...}' lines)."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        m = re.search(r"script (\{.*\})\s*$", line)
        s = m.group(1) if m else (line if line.startswith("{") else None)
        if s:
            try:
                out.append(json.loads(s))
            except ValueError:
                pass
    return out


def errors_in(lines):
    return [l for l in lines if "error" in l]


def beat_table(lines, ts, max_late_frames):
    """Scheduled vs actual of every recorded beat (clip seconds); returns (rows, worst frames)."""
    rows, worst = [], 0.0
    print("   beat  action      scheduled   actual     delta       target")
    for l in lines:
        if "beat" not in l or l.get("warmup") or "actual" not in l:
            continue
        d = l["actual"] - l["scheduled"]
        frames = d * FPS
        worst = max(worst, abs(frames))
        rows.append((l["beat"], l["action"], l["scheduled"], l["actual"], d, l.get("target") or l.get("name") or l.get("text") or ""))
        print(f"   {l['beat']:>4}  {l['action']:<10}  {l['scheduled']:8.3f}  {l['actual']:8.3f}  {d * 1000:+6.0f} ms {frames:+5.2f} fr  {rows[-1][5]}")
    print(f"   worst |delta| {worst:.2f} frames (limit {max_late_frames}); {len(rows)} beats")
    return rows, worst


# ---------------------------------------------------------------- the device

def wait_for_quiet_host(max_load, timeout=1200):
    t0 = time.time()
    while True:
        load = os.getloadavg()[0]
        if load < max_load:
            return load
        if time.time() - t0 > timeout:
            print(f"   host still busy (1-min load {load:.1f} >= {max_load}); recording anyway")
            return load
        print(f"   waiting for a quiet Mac: 1-min load {load:.1f} (need < {max_load})")
        time.sleep(20)


def setup_device(dev, clip_dir, profile_name, lang_setup=None):
    env = dict(os.environ, ANDROID_SERIAL=dev.serial, PKG=PKG, PROFILE_JSON=profile_name)
    sh("bash", DEVICE_SETUP, clip_dir, "fast", env=env)
    if profile_name != "profile.json":
        # "<dir>/<file>" relative to the app's promo-demo dir (a system property holds 91 bytes at most; the absolute
        # path of a long clip name does not fit)
        dev.shell("setprop", "debug.tg.promo_demo", f"{os.path.basename(clip_dir)}/{profile_name}")


def set_clock(dev, profile):
    clock = profile.get("clock", {})
    date, tm = clock.get("date", "2026-10-27"), clock.get("time", "10:30 PM")
    fmt = "%Y-%m-%d %I:%M %p" if ("AM" in tm.upper() or "PM" in tm.upper()) else "%Y-%m-%d %H:%M"
    t = time.strptime(f"{date} {tm}", fmt)
    dev.shell("date", time.strftime("%m%d%H%M%Y.%S", t), capture=True, check=False)


def launch(dev, clip_dir, ts):
    dev.shell("am", "force-stop", PKG)
    dev.adb("logcat", "-c")
    dev.shell("am", "start", "-W", "-n", f"{PKG}/{ACTIVITY}", "--es", "demo", os.path.basename(clip_dir), capture=True)
    if not dev.wait_for_logcat("seeded", timeout=60):
        raise SystemExit("the app did not report demo seeding; see `adb logcat -s PromoDemo`")
    log = dev.logcat()
    if "script loaded" not in log:
        raise SystemExit("the app did not load the script (profile \"script\" key / script.json pushed?); see `adb logcat -s PromoDemo`")
    time.sleep(1.4 + 0.3 * ts)  # the chat list's first layout


def status_bar_icons(png_bytes, frm=0.55):
    """(number of icon blobs on the right part of the status bar from `frm` of the width, the strip) from a screenshot
    (script "statusBarFrom": a chat whose content shows through the status bar counts its text as icons)."""
    import io
    import numpy as np
    from PIL import Image
    img = np.asarray(Image.open(io.BytesIO(png_bytes)).convert("L")).astype(np.int16)
    strip = img[:STATUS_BAR_PX]
    bg = int(np.median(strip))
    right = strip[:, int(strip.shape[1] * frm):]
    # Estimate contrast against the local area directly above the status
    # icons. A single median over the full gradient can merge two icons.
    if frm==0.84:
        bg=np.median(right[:35],axis=0)[None,:]
    lit = ((right > 235) if frm == 0.84321 else (np.abs(right - bg) > 40)).any(axis=0)
    blobs, gap, inside = 0, 0, False
    for col in lit:
        if col:
            if not inside:
                blobs += 1
                inside = True
            gap = 0
        else:
            gap += 1
            if gap >= 8:
                inside = False
    return blobs, strip


def status_bar_ok(dev, frm=0.55, check_notifications=False):
    a, strip_a = status_bar_icons(dev.screencap(), frm)
    time.sleep(1.5)
    b, strip_b = status_bar_icons(dev.screencap(), frm)
    import numpy as np
    changed = int((np.abs(strip_a - strip_b) > 30).sum())
    ok = a == 2 and b == 2 and changed <= 30
    if check_notifications:
        # This scene starts on a pale green blur. Dark pixels immediately
        # to the right of 10:30 are notifications, even if Wi-Fi and battery
        # meet the test on the other side of the status bar.
        area = strip_b[45:99, 198:405]
        if (area < np.median(area) - 52).sum() > 100:
            print("   Notification icons next to clock, resetting SystemUI")
            ok = False
    print(f"   status bar: icons on the right {a} / {b} (want 2: Wi-Fi, battery), pixels changed between the shots {changed} -> {'OK' if ok else 'BAD'}")
    return ok


def redo_status_bar(dev, profile):
    clock = profile.get("clock", {})
    tm = clock.get("time", "10:30 PM").upper().replace("AM", "").replace("PM", "").strip()
    h, m = tm.split(":")[:2]
    hhmm = f"{int(h) % 12 + (12 if 'PM' in clock.get('time', '').upper() and int(h) < 12 else 0):02d}{int(m):02d}"
    def d(*args):
        dev.shell("am", "broadcast", "-a", "com.android.systemui.demo", *args, capture=True)
    d("-e", "command", "exit")
    time.sleep(1.0)
    d("-e", "command", "enter")
    d("-e", "command", "clock", "-e", "hhmm", hhmm)
    d("-e", "command", "battery", "-e", "level", "100", "-e", "plugged", "false")
    d("-e", "command", "network", "-e", "wifi", "show", "-e", "level", "4", "-e", "fully", "true")
    d("-e", "command", "network", "-e", "mobile", "hide")
    d("-e", "command", "network", "-e", "nosim", "hide")
    d("-e", "command", "network", "-e", "airplane", "hide")
    d("-e", "command", "notifications", "-e", "visible", "false")
    d("-e", "command", "status", "-e", "volume", "hide", "-e", "bluetooth", "hide", "-e", "location", "hide", "-e", "alarm", "hide",
      "-e", "sync", "hide", "-e", "eri", "hide", "-e", "mute", "hide", "-e", "speakerphone", "hide")
    time.sleep(2.0)


def ensure_no_decorations(dev):
    """Stage 2 gate (DECISIONS.md item 9): SystemUI's ScreenDecorations (the Pixel emulation overlay's camera cutout
    fill and rounded screen corners) must not be on screen. debug.disable_screen_decorations + a SystemUI restart removes
    them and keeps the status-bar inset; the property is lost on every boot, so it is checked before every take."""
    layers = dev.adb("shell", "dumpsys", "SurfaceFlinger", "--list", capture=True)
    prop = dev.adb("shell", "getprop", "debug.disable_screen_decorations", capture=True).strip()
    if prop == "true" and "ScreenDecor" not in layers:
        return
    print("   screen decorations are on (camera cutout / rounded corners): switching them off, restarting SystemUI")
    dev.adb("root", capture=True)
    time.sleep(1.5)
    dev.adb("shell", "setprop", "debug.disable_screen_decorations", "true", capture=True)
    dev.adb("shell", "pkill", "-f", "com.android.systemui", capture=True)
    time.sleep(12)
    layers = dev.adb("shell", "dumpsys", "SurfaceFlinger", "--list", capture=True)
    if "ScreenDecor" in layers:
        raise SystemExit("screen decorations (cutout / rounded corners) are still drawn; see pipeline/tools/emu_up.sh no_decorations")


def ensure_status_bar(dev, profile, tries=4, frm=0.55, check_notifications=False):
    for attempt in range(tries):
        if status_bar_ok(dev, frm, check_notifications):
            return True
        print(f"   status bar not clean, re-entering SystemUI demo mode ({attempt + 1}/{tries})")
        redo_status_bar(dev, profile)
    return False


# ---------------------------------------------------------------- recording

def start_recording(dev, path):
    if os.path.exists(path):
        os.remove(path)
    if " " in path:
        raise SystemExit(f"the emulator recorder cannot take a path with spaces: {path}")
    out = dev.adb("emu", "screenrecord", "start", "--fps", str(FPS), "--bit-rate", "10M", "--time-limit", "600", os.path.abspath(path), capture=True)
    if "OK" not in out:
        raise SystemExit("emulator screenrecord did not start: " + out)


def stop_recording(dev, path):
    dev.adb("emu", "screenrecord", "stop", capture=True)
    for _ in range(120):  # the recorder finishes the file asynchronously
        if os.path.exists(path) and os.path.getsize(path) > 0:
            time.sleep(1.5)
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width", "-of", "csv=p=0", path], capture_output=True, text=True)
            if r.returncode == 0 and r.stdout.strip():
                return
        time.sleep(0.5)
    raise SystemExit("recording file never became readable: " + path)


def find_flash(raw, window):
    """The recording time (s) of the black flash the app draws at 'positioned': the first dark, flat frame in the window."""
    import numpy as np
    pts = capture_check.frame_pts(raw)
    frames = capture_check.decoded_frames(raw)
    n = min(len(pts), len(frames))
    lo, hi = window
    # below the status bar (its icons stay lit) and above the navigation pill (white on a dark theme: its std alone is ~8)
    body = frames[:, int(frames.shape[1] * STATUS_BAR_PX / 2622.0) + 1:frames.shape[1] - int(frames.shape[1] * NAV_BAR_PX / 2622.0), :]
    for i in range(n):
        if pts[i] < lo:
            continue
        if pts[i] > hi:
            break
        f = body[i].astype(np.int16)
        if f.mean() < 24 and f.std() < 8:
            j = i
            while j + 1 < n and body[j + 1].mean() < 24 and body[j + 1].std() < 8:
                j += 1
            print(f"   flash: frames {i}..{j} of the raw take, {pts[i]:.3f}..{pts[j]:.3f} s (window {lo:.1f}..{hi:.1f} s)")
            return float(pts[i])
    raise SystemExit(f"no black flash found in the raw take between {lo:.1f} and {hi:.1f} s (positioned marker)")


def contact_sheet(video, out, every=15, cols=8, tile_w=200, size=(1206, 2622)):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    w, h = size
    tw, th = tile_w, int(round(h * tile_w / w))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"select='not(mod(n\\,{every}))',scale={tw}:{th}", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    tiles = np.frombuffer(raw, np.uint8).reshape(-1, th, tw, 3)
    rows = (len(tiles) + cols - 1) // cols
    label_h = 18
    sheet = Image.new("RGB", (cols * (tw + 4), rows * (th + label_h + 4)), (40, 40, 40))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=13)
    except TypeError:
        font = ImageFont.load_default()
    for k, tile in enumerate(tiles):
        x, y = (k % cols) * (tw + 4), (k // cols) * (th + label_h + 4)
        sheet.paste(Image.fromarray(tile), (x, y + label_h))
        draw.text((x + 2, y + 2), f"f{k * every}  t={k * every / FPS:.2f}s", fill=(255, 255, 255), font=font)
    sheet.save(out)
    print(f"   contact sheet: {out} ({len(tiles)} tiles, every {every}th frame)")


def probe(path):
    out = sh("ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
             "stream=width,height,r_frame_rate,nb_read_frames,duration", "-of", "json", path, capture=True)
    return json.loads(out)["streams"][0]


class NotGood(Exception):
    pass


def process_take(raw, take, script, ts, names, args):
    """Speed-up + checks + sheet from the raw take and the take's anchors; raises NotGood when a re-take is needed."""
    width, height = takes.frame_size(raw)
    flash = find_flash(raw, (take["go_offset"] - 1.0, take["go_offset"] + 6.0))
    start = flash + script["lead"] * ts  # frame 0 of the intermediate = positioned + lead
    count = int(round((script["duration"] + script["tail"]) * FPS))
    print(f"   intermediate: {count} frames at 60 fps from raw {start:.3f} s (flash {flash:.3f} s + lead {script['lead']} s x {ts:g})")
    choice = takes.normalize(raw, ts, names["cut"], start=start, count=count)
    info = probe(names["cut"])
    print(f"   {names['cut']}: {info['width']}x{info['height']} @ {info['r_frame_rate']}, {info.get('nb_read_frames')} frames (ffprobe -count_frames)")
    if int(info.get("nb_read_frames", 0)) != count or info["r_frame_rate"] != f"{FPS}/1" or int(info["width"]) != width:
        raise SystemExit("the intermediate is not the expected constant 60 fps stream")
    r = capture_check.analyze(names["cut"], 20.0, 59.0)
    print(f"   sped-up stream: mean {r['mean_fps']:.1f} fps, max gap during motion {r['max_gap_ms_during_motion']:.0f} ms, repeated frames during motion "
          f"{r['repeated_frames_during_motion']}, distinct fps during motion {r['unique_fps_during_motion']:.1f}")
    drops = takes.classify_repeats(raw, ts, 0, names["cut"], choice)
    holds = takes.holds_in_motion(names["cut"], size=(width, height))
    contact_sheet(names["cut"], names["sheet"], size=(width, height))
    lines = take["lines"]
    rows, worst = beat_table(lines, ts, args.max_late_frames)
    bad = []
    if r["max_gap_ms_during_motion"] > 20.0:
        bad.append(f"capture gap {r['max_gap_ms_during_motion']:.0f} ms")
    if drops:
        bad.append(f"{drops} repeated frames not the app's own")
    if holds:
        bad.append(f"{holds} holds in motion")
    if worst > args.max_late_frames + 1e-6:
        bad.append(f"a beat {worst:.2f} frames off schedule")
    if bad and not args.allow_bad_capture:
        raise NotGood("; ".join(bad))
    return rows


def finish(names, script, taps_path, args):
    if not os.path.exists(FINISH):
        print(f"   finish_clip.py not found at {FINISH}; the intermediate and taps.json are ready for it")
        return
    frames = int(round(script["duration"] * FPS))
    py = sys.executable
    cmd = [py, FINISH, "finish", "--in", names["cut"], "--out", names["mp4"], "--region", script.get("region", "top"),
           "--frames", str(frames), "--taps", taps_path, "--seam", args.seam]
    if args.allow_seam:
        cmd.append("--allow-seam")
    print("   " + " ".join(cmd[1:]))
    subprocess.run(cmd, check=True)
    verify = [py, FINISH, "verify", "--in", names["mp4"], "--sheet", names["mp4"] + ".contact.png"]
    if os.path.exists(names.get("taps", "")):
        verify += ["--taps", names["taps"]]  # the ring's touch-down frame is not a hold (finish_clip.py verify)
    if args.seam == "force":
        verify.append("--loop")
    if str(script.get("region", "top")) == "top":
        verify += ["--status-bar", "android"]  # stage-2 gate: no corner masks / camera cutout on frame 0
    print("   " + " ".join(verify[1:]))
    subprocess.run(verify, check=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip_dir")
    ap.add_argument("--profile", default=None)
    ap.add_argument("--lang", default=None)
    ap.add_argument("--serial", default=None)
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--max-late-frames", type=float, default=2.0)
    ap.add_argument("--seam", choices=("force", "check", "none"), default="force")
    ap.add_argument("--allow-seam", action="store_true")
    ap.add_argument("--allow-bad-capture", action="store_true")
    ap.add_argument("--reencode", action="store_true")
    ap.add_argument("--skip-finish", action="store_true")
    ap.add_argument("--max-load", type=float, default=15.0)
    args = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)
    load_env()
    for tool in ("adb", "ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            sys.exit(f"{tool} not found on PATH")
    clip_dir = os.path.abspath(args.clip_dir)
    lang = args.lang
    profile_name = args.profile
    if profile_name is None:
        cand = f"profile.android.{lang}.json" if lang else None
        profile_name = cand if cand and os.path.exists(os.path.join(clip_dir, cand)) else "profile.android.json"
    profile_path = os.path.join(clip_dir, profile_name)
    if not os.path.exists(profile_path):
        sys.exit(f"profile not found: {profile_path}")
    profile = json.load(open(profile_path, encoding="utf-8"))
    script_name = profile.get("script") or "script.json"
    script = json.load(open(os.path.join(clip_dir, script_name), encoding="utf-8"))
    script.setdefault("lead", 0.5)
    script.setdefault("tail", 0.5)
    lang = lang or script.get("language", "en")
    ts = float(profile.get("capture", {}).get("timeScale", 1.0))
    feature = script.get("feature") or os.path.basename(clip_dir)
    out_dir = os.path.join(clip_dir, "out")
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, f"{feature}.android.{lang}")
    names = {"raw": base + ".raw.webm", "cut": base + ".cut.mov", "log": base + ".log", "taps": base + ".taps.json",
             "sheet": base + ".sheet.png", "take": base + ".take.json", "mp4": base + ".mp4"}
    print(f"== {feature}.android.{lang}: profile {profile_name}, script {script_name}, timeScale {ts:g}, duration {script['duration']} s "
          f"(+ lead {script['lead']} s, tail {script['tail']} s), {len(script.get('beats', []))} beats, warmup {script.get('warmup', False)}")
    dev = Device(args.serial or os.environ.get("ANDROID_SERIAL", DEFAULT_SERIAL))

    if args.reencode:
        if not (os.path.exists(names["raw"]) and os.path.exists(names["take"])):
            sys.exit(f"--reencode needs {names['raw']} and {names['take']}")
        take = json.load(open(names["take"]))
        rows = process_take(names["raw"], take, script, ts, names, args)
        if not args.skip_finish:
            finish(names, script, names["taps"], args)
        return

    if not args.no_install and feature in ("animated_userpics", "business_intro", "gifts", "profile_badge"):
        apk=os.path.join(os.environ["W"], "studio.apk")
        print("installing studio APK",apk)
        dev.adb("install","-r","-t",apk,capture=True)
    if not args.no_install:
        if not os.path.exists(APK):
            sys.exit(f"APK not found: {APK}")
        print("   installing", APK)
        dev.adb("install", "-r", "-t", APK, capture=True)

    for attempt in range(1, args.retries + 2):
        print(f"== take {attempt}")
        ensure_no_decorations(dev)  # before the app starts: a SystemUI restart under a positioned app would move it
        load = wait_for_quiet_host(args.max_load)
        print(f"   host 1-min load {load:.1f}")
        setup_device(dev, clip_dir, profile_name)
        launch(dev, clip_dir, ts)
        # the start state, the warm-up and the reset, inside the app
        dev.adb("logcat", "-c")
        dev.command("script", {"stage": "prepare"})
        budget = (script["duration"] + script["tail"]) * ts + 90
        if not dev.wait_for_logcat('"event":"ready"', timeout=budget):
            open(names["log"], "w").write(dev.logcat())
            raise SystemExit(f"the app never reported the script's ready event (see {names['log']})")
        prep_errors = errors_in(script_lines(dev.logcat()))
        if prep_errors:
            open(names["log"], "w").write(dev.logcat())
            for e in prep_errors:
                print("   ERROR", json.dumps(e, ensure_ascii=False))
            raise SystemExit(f"the prepare stage (start state / warm-up) reported errors (see {names['log']})")
        if not ensure_status_bar(dev, profile, frm=(0.84321 if feature=="last_seen" and profile_name=="profile.android.B.json" else float(script.get("statusBarFrom", 0.55))), check_notifications=feature=="business_intro"):
            raise SystemExit("the status bar never showed exactly the clock, Wi-Fi and the battery")
        set_clock(dev, profile)
        if not dev.wait_for_stable_screen(max_pixels=int(script.get("stableMaxPixels", 0))):
            raise SystemExit("the start screen never became still")
        time.sleep(1.0)
        # the emulator console splits its command on spaces: record under a space-free path, move the file afterwards
        rec_dir = os.path.join(os.environ['W'], 'tmp')
        scratch = None
        if any(c.isspace() for c in rec_dir):
            import tempfile
            scratch = tempfile.TemporaryDirectory(dir='/tmp', prefix='tg-paywall-recording-')
            rec_dir = scratch.name
        os.makedirs(rec_dir, exist_ok=True)
        raw_tmp = os.path.join(rec_dir, f"{feature}.android.{lang}.{os.getpid()}.webm")
        start_recording(dev, raw_tmp)
        t_rec = time.time()
        try:
            time.sleep(2.0)  # the recorder's start re-lays out the activity; a still stretch before the flash
            dev.adb("logcat", "-c")
            t_go = time.time()
            dev.command("script", {"stage": "go"})
            if not dev.wait_for_logcat('"event":"done"', timeout=(script["lead"] + script["duration"] + script["tail"]) * ts + 60):
                raise SystemExit("the app never reported the script's done event (adb logcat -s PromoDemo)")
            time.sleep(1.0)
        finally:
            stop_recording(dev, raw_tmp)
            logcat = dev.logcat()
        app_log = dev.read_app_file("files/promo-demo/out/autopilot.log") or ""
        taps = dev.read_app_file("files/promo-demo/out/taps.json")
        with open(names["log"], "w", encoding="utf-8") as f:
            f.write("# autopilot.log\n" + app_log + "\n# logcat PromoDemo\n" + logcat)
        lines = script_lines(app_log) or script_lines(logcat)
        take_errors = errors_in([l for l in lines if not l.get("warmup")])
        if take_errors:
            for e in take_errors:
                print("   ERROR", json.dumps(e, ensure_ascii=False))
            raise SystemExit(f"the take reported errors (see {names['log']})")
        if not taps:
            raise SystemExit("taps.json was not written by the app")
        with open(names["taps"], "w", encoding="utf-8") as f:
            f.write(taps)
        positioned = next((l for l in lines if l.get("event") == "positioned"), None)
        done = next((l for l in lines if l.get("event") == "done"), None)
        if not positioned or not done:
            raise SystemExit("the log has no positioned / done events")
        take = {"go_offset": t_go - t_rec, "positioned_uptime": positioned["uptime"], "t0_uptime": positioned["t0"], "timeScale": ts,
                "lines": [l for l in lines if not l.get("warmup")], "attempt": attempt, "recorded_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        if scratch is not None:
            shutil.move(raw_tmp, names["raw"])
            scratch.cleanup()
        else:
            os.replace(raw_tmp, names["raw"])
        with open(names["take"], "w", encoding="utf-8") as f:
            json.dump(take, f, indent=1, ensure_ascii=False)
        print(f"   raw take: {names['raw']}; taps: {json.loads(taps).get('taps') and len(json.loads(taps)['taps'])} touches")
        try:
            rows, worst = beat_table(take["lines"], ts, args.max_late_frames)
            break
        except NotGood as e:
            print(f"   take {attempt} rejected: {e}")
            if attempt > args.retries:
                raise SystemExit(f"no good take after {attempt} attempts: {e}")
    if not args.skip_finish:
        finish(names, script, names["taps"], args)
    print("done:", names["cut"], "->", names["mp4"] if os.path.exists(names["mp4"]) else "(not finished)")


if __name__ == "__main__":
    main()
