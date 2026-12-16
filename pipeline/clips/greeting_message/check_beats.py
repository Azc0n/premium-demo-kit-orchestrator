#!/usr/bin/env python3
"""Beat-onset check of a greeting_message take against the storyboard (pipeline/storyboards/greeting_message.md).
Adapted from away_message/check_beats.py: typing f34 (glyphs; the placeholder clears with the first one), the send
f92 (bubble), the greeting f122, the reset f241; the wallpaper gradient moves after the send (500 ms) and steps back
in the reset (300 ms) on Android, so the send/reply "last changed" frames include it and are reported, not judged.

    python3 check_beats.py out/greeting_message.android.en.mp4 out/greeting_message.android.en.log

Decodes the delivered clip (the exact ffmpeg chain of finish_clip.py) and measures the per-frame change of three
regions of the 780x1170 frame: the composer's left part (x < 225 px, y >= 1075: the emoji button, the placeholder
and the first glyphs; the ring on the field, centred near (380, 1123) px, reaches x 226 at its largest), the chat
area (y 300..970 px, below the header and above both rings' reach) with the greeting sticker's rectangle masked out
(from the log's t0 geometry: the sticker animates on its own through the whole clip), and the sticker rectangle
itself. Reported per storyboard beat: the first changed frame, the peak and the last changed frame — typing f30
(the placeholder disappears), the send f91-92 (the bubble rises, the card shrinks away, settled by f113), the away
message f120 (settled f150), the static hold f151-240, the reset f241 (the old clip settled at f253; ours is the app's
own delete fade and the card's fade-and-scale) and the empty tail, whose only motion must be the sticker and the end of the gradient step. x264
re-encodes frames 60, 120, 180, 240 and the seam copy 269 as IDR (-g 60): steps up to ~1/255 against their
neighbours in the delivered file, so the thresholds sit above that noise. The autopilot log's actual beat times are
printed beside the schedule, and the t0 / end geometry lines compared (the card's rect and the sticker's frame).
Exit code 1 when an onset is more than 6 frames off, something besides the sticker moves in the holds, the end state
differs from the start, or the seam is not bit-identical.

Stage 2 (2026-11-13, DECISIONS 32 + 3): the placeholder fades over 6 frames from f36 (two frames after the type beat)
instead of vanishing at f35, so the typing onset is judged with its own lower threshold (TYPING, the composer band is
still to 0.02/255 before it) against f36; the take's log must carry the "placeholder fade" event; the sticker is
driven to the old clip's phase: the t0 geometry must log drivenFrame 0 (1 or 171 with the content tick on the frame
grid) — the open-mouth "Hi" on frame 0.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

FPS = 60
W, H = 780, 1170
SCALE = 780 / 1206          # output px per screen px
TOL = 6
MOTION = 1.0                # mean abs grey (0..255) over the region; the IDR steps stay below it
TYPING = 0.4                # stage 2: the placeholder's 100 ms fade changes the composer band by ~0.8/255 per frame
TYPING_ONSET = 36           # stage 2: the fade starts hintFadeLag (2) frames after the type beat at f34
HOLD = 1.0


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-fps_mode", "passthrough",
                          "-vf", "scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv,format=gray",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def script_lines(text):
    out, seen = [], set()
    for line in text.splitlines():
        m = re.search(r"(\{.*\})\s*$", line.strip())
        if m:
            try:
                o = json.loads(m.group(1))
            except ValueError:
                continue
            key = json.dumps(o, sort_keys=True)
            if key not in seen:   # the .log holds autopilot.log and then logcat's copy of the same lines
                seen.add(key)
                out.append(o)
    return out


def first_peak_last(diffs, lo, hi, thr):
    """diffs[i] = frame i -> i+1 (the change is visible in frame i+1); returns frame numbers."""
    idx = [i for i in range(lo, min(hi, len(diffs))) if diffs[i] > thr]
    if not idx:
        return None, None, None
    peak = max(idx, key=lambda i: diffs[i])
    return idx[0] + 1, peak + 1, idx[-1] + 1


def region_diffs(frames, y0, y1, x0, x1, mask=None):
    body = frames[:, y0:y1, x0:x1]
    if mask is not None:
        body = body * mask[None, :, :]
    n = len(body)
    return [float(np.abs(body[i + 1] - body[i]).mean()) for i in range(n - 1)]


def main():
    clip, log = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
    lines = script_lines(open(log, encoding="utf-8").read()) if log else []
    all_lines = list(lines)
    # the go stage only: the prepare stage (start state, warm-up, reset) logs the same events first
    starts = [i for i, l in enumerate(lines) if l.get("event") == "positioned"]
    if starts:
        # the .log holds autopilot.log and then logcat's copy (deduplicated): take the last positioned whose stage still
        # carries its geometry lines
        for st in reversed(starts):
            if any(l.get("event") == "geometry" and l.get("tag") == "t0" for l in lines[st:]):
                lines = lines[st:]
                break
    geo = {l.get("tag"): l for l in lines if l.get("event") == "geometry" and not l.get("warmup")}
    # a go-stage geometry line identical to the warm-up's was dropped by the de-duplication: identical content, take it
    for l in all_lines:
        if l.get("event") == "geometry" and l.get("tag") not in geo:
            geo[l.get("tag")] = l
    t0, end = geo.get("t0"), geo.get("end")
    g = decode(clip)
    n = len(g)
    print(f"{clip}: {n} frames; motion threshold {MOTION}/255")
    # the sticker's rectangle (output px) from the t0 geometry, else a generous centre block
    sx0, sy0, sx1, sy1 = 250, 480, 530, 780
    card = t0.get("greeting") if t0 else None
    if card and "sticker" in card:
        s = card["sticker"]
        size = int(round(s["size"] * SCALE))
        sy0 = int(s["top"] * SCALE) - 4
        sy1 = sy0 + size + 8
        sx0 = int((card["left"] + card["width"] / 2) * SCALE) - size // 2 - 4
        sx1 = sx0 + size + 8
    print(f"  sticker rect (output px): x {sx0}..{sx1}, y {sy0}..{sy1}")
    LY0, LY1 = 300, 970
    mask = np.ones((LY1 - LY0, W), np.float32)
    mask[max(0, sy0 - LY0):max(0, sy1 - LY0), max(0, sx0):min(W, sx1)] = 0
    list_d = region_diffs(g, LY0, LY1, 0, W, mask)
    comp_d = region_diffs(g, 1075, H, 0, 225)
    stick_d = region_diffs(g, max(0, sy0), min(H, sy1), max(0, sx0), min(W, sx1))
    bad = []
    # typing: the placeholder disappears, glyphs roll in (the composer's left part)
    # from f31: before it the approach ring of the field tap (it lands on f30) sweeps the band's right edge and reads as a change at the lower threshold
    first, peak, last = first_peak_last(comp_d, 31, 70, TYPING)
    print(f"  typing   first changed frame {first} (type beat f34, placeholder fade from f{TYPING_ONSET}; delta to {TYPING_ONSET} {first - TYPING_ONSET if first else None:+}), peak {peak}, last changed {last} (old clip: last glyph f57)")
    if first is None or abs(first - TYPING_ONSET) > TOL:
        bad.append(f"typing onset {first} vs {TYPING_ONSET}")
    # stage 2: no single-frame vanish of the placeholder (stage 1: 4.8/255 in one frame at f35; a 6-frame fade stays below 2)
    jump = max(comp_d[30:44]) if len(comp_d) > 44 else 0.0
    print(f"  placeholder: largest one-frame change of the composer band in f31-f44 {jump:.2f} (a vanish in one frame reads ~4.8, the fade ~1)")
    if jump > 2.5:
        bad.append(f"the placeholder vanished in one frame ({jump:.2f})")
    # send: the bubble rises into the list, the card shrinks away (the list area without the sticker)
    first, peak, last = first_peak_last(list_d, 80, 118, MOTION)
    print(f"  send     first changed frame {first} (storyboard 92, delta {first - 92 if first else None:+}), peak {peak} (storyboard ~f96), last changed {last} (storyboard static from 114)")
    if first is None or abs(first - 92) > TOL:
        bad.append(f"send onset {first} vs 92")
    if last is not None and last > 113 + TOL:
        print(f"  (send region still changing at {last}: the wallpaper gradient's 500 ms step after the send, reported only)")
    # the away message slides in
    first, peak, last = first_peak_last(list_d, 116, 175, MOTION)
    print(f"  greeting first changed frame {first} (storyboard 122, delta {first - 122 if first else None:+}), peak {peak} (storyboard ~f130), last changed {last} (storyboard settles 150)")
    if first is None or abs(first - 122) > TOL:
        bad.append(f"greeting onset {first} vs 122")
    if last is not None and last > 150 + TOL:
        bad.append(f"reply still moving at {last}")
    hold = [(i + 1, round(list_d[i], 2)) for i in range(156, 239) if list_d[i] > HOLD]
    print(f"  result hold 157-239: frames with motion {hold or 'none'}")
    if hold:
        bad.append(f"motion in the result hold: {hold}")
    # the reset: both messages removed, the card back
    first, peak, last = first_peak_last(list_d, 236, n - 1, MOTION)
    print(f"  reset    first changed frame {first} (storyboard 241, delta {first - 241 if first else None:+}), peak {peak}, last changed {last} (old clip settled ~253)")
    if first is None or abs(first - 241) > TOL:
        bad.append(f"reset onset {first} vs 241")
    if last is not None and last > n - 1 - 3:
        bad.append(f"reset still moving at {last} (the tail must be still)")
    tail = [(i + 1, round(list_d[i], 2)) for i in range(max(0, last or 256), n - 1) if list_d[i] > HOLD] if last else []
    print(f"  tail after the reset: frames with motion besides the sticker {tail or 'none'}; sticker region motion per frame in the last 20: " +
          " ".join(f"{d:.2f}" for d in stick_d[-20:]))
    seam = float(np.abs(g[-1] - g[0]).mean())
    print(f"  seam: last vs first frame mean abs grey {seam:.4f} ({'bit-identical' if seam == 0 else 'NOT identical'})")
    if seam > 0.0001:
        bad.append(f"seam {seam:.4f}")
    # the sticker's phase on the captured pixels: the intermediate's frame n-1 (the finisher replaces it with a copy of
    # frame 0 in the delivered file) must show the sticker where frame 0 shows it — one sticker step is >= 2.5/255 in
    # the sticker rect for the Waving Hand, a matching phase < 0.5
    cut = clip.replace(".mp4", ".cut.mov")
    phase_ok = None
    if os.path.exists(cut):
        try:
            rawc = subprocess.run(["ffmpeg", "-v", "error", "-i", cut, "-fps_mode", "passthrough", "-vf",
                                   "scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv,format=gray",
                                   "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
            gc = np.frombuffer(rawc, np.uint8).reshape(-1, 2622, 1206).astype(np.float32)
            cx0, cx1 = int(sx0 / SCALE), int(sx1 / SCALE)
            cy0, cy1 = int(sy0 / SCALE), int(sy1 / SCALE)
            rect = lambda i: gc[i, cy0:cy1, cx0:cx1]
            last = float(np.abs(rect(n - 1) - rect(0)).mean())
            before = float(np.abs(rect(n - 2) - rect(0)).mean())
            after = float(np.abs(rect(n) - rect(0)).mean()) if len(gc) > n else float("nan")
            phase_ok = last < 0.5
            print(f"  sticker phase (intermediate, sticker rect): captured f{n - 1} vs f0 {last:.2f}, f{n - 2} vs f0 {before:.2f}, f{n} vs f0 {after:.2f} -> {'same frame' if phase_ok else 'DIFFERENT'}")
            if not phase_ok:
                bad.append(f"sticker phase: captured f{n - 1} differs from f0 by {last:.2f} in the sticker rect")
        except Exception as e:
            print(f"  sticker phase: intermediate not measured ({e})")
    if lines:
        print("  autopilot beats (recorded take):")
        for l in lines:
            if "beat" in l and not l.get("warmup") and "actual" in l and l["action"] in ("tap", "longPress", "drag", "type", "command"):
                d = (l["actual"] - l["scheduled"]) * FPS
                where = f" at ({l.get('x')}, {l.get('y')}) dp" if "x" in l else ""
                print(f"    beat {l['beat']} {l['action']:<8} scheduled {l['scheduled']:.3f} actual {l['actual']:.3f} ({d:+.2f} fr) {l.get('target') or l.get('name') or l.get('text') or ''}{where}")
        for l in lines:
            if l.get("event") in ("greeting sticker restart", "message injected", "chat cleared", "usefulHeight") and not l.get("warmup"):
                print(f"    {json.dumps(l, ensure_ascii=False)}")
        for l in lines:
            if l.get("event") == "greeting sticker restart" and not l.get("warmup"):
                late = l.get("lateMs", 0)
                if late < 10 or late > 73:
                    print(f"    note: the restart tick sits {late} ms after its beat time, within a vsync of the clip's frame grid: "
                          "the captured frame at the loop ends may fall on either side of the sticker's swap (check the seam diff of the finisher)")
                break
        # all_lines: the take's event line equals the warm-up's (same armedAt / lagMs) and is dropped by the de-duplication
        if log and not any(l.get("event") == "placeholder fade" for l in all_lines):
            bad.append('no "placeholder fade" event in the log (the type beat must carry no target)')
        if t0 and (t0.get("greeting") or {}).get("drivenFrame") not in (0, 1, 171):
            bad.append(f"sticker phase at t0: drivenFrame {(t0.get('greeting') or {}).get('drivenFrame')} (want 0 = the open-mouth Hi)")
        if t0 and end:
            c0, c1 = t0.get("greeting") or {}, end.get("greeting") or {}
            same = c0.get("top") == c1.get("top") and c0.get("height") == c1.get("height") and c0.get("left") == c1.get("left")
            # the phase: the frame the driver set on its last tick (playGreetingSticker drives the sticker per content tick);
            # the drawable's own counter (stickerFrame) is the next frame to decode and may read one ahead
            p0 = c0.get("drivenFrame", c0.get("stickerFrame"))
            p1 = c1.get("drivenFrame", c1.get("stickerFrame"))
            print(f"  geometry t0 vs end: card top {c0.get('top')} / {c1.get('top')} px, height {c0.get('height')} / {c1.get('height')}, "
                  f"sticker phase {p0} / {p1} of {c0.get('stickerFrames')} (driven {c0.get('drivenFrame')} / {c1.get('drivenFrame')}, counter {c0.get('stickerFrame')} / {c1.get('stickerFrame')}), "
                  f"running {c0.get('stickerRunning')} / {c1.get('stickerRunning')}, screen {t0.get('screen')} / {end.get('screen')} -> {'equal' if same else 'DIFFER'}")
            if not same or t0.get("screen") != end.get("screen"):
                bad.append("geometry t0 != end")
            if p0 != p1 and phase_ok is None:
                bad.append(f"sticker phase t0 {p0} != end {p1}")
            elif p0 != p1:
                print(f"  (the logged frames differ by {abs(p0 - p1)}: logGeometry samples the driver's counter at the beat's instant, which races a tick "
                      "sitting on the frame grid; the pixels above are the judge)")
        elif log:
            bad.append("no t0/end geometry in the log")
    if bad:
        print("FAIL:", "; ".join(bad))
        sys.exit(1)
    print("OK: every onset within ±6 frames, nothing but the sticker moves in the holds, the end state equals the start")


if __name__ == "__main__":
    main()
