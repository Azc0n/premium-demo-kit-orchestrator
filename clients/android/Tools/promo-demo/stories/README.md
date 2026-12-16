# Stories promo clips ("Superfast Videos and Stories")

Two screen recordings of the **real Telegram Android app** (this tree, 13.0.1) running fully offline in
the promo-demo mode, for the telegram.org blog post about faster stories/video loading:

| Clip | File | What it shows | Length |
|---|---|---|---|
| 1 "before" | `clips/stories-before.mp4` | chat list → stories header expands → first story opens **and keeps loading** (blurred first frame, continuous shimmer, pulsing progress line) → tap to 2nd and 3rd story, still loading, ends on the settled 3rd story | 5.0 s |
| 2 "after" | `clips/stories-after.mp4` | same start, but every story **plays instantly** (≈2 s of video each, ≤ 3 s on screen with its transition), advanced by taps; the viewer is closed and the chat list returns to exactly the first frame of clip 1 | ≤ 10 s |

Both are H.264 mp4, **1280×2856 (Pixel 10 Pro), 60 fps constant**, no device frame, no audio.
`clips/<name>-first.png` / `clips/<name>-last.png` are the first/last frames the script extracted for
verification. Everything visible is English; all strings come from `profile.json` plus the app's own
localization (see "Another language" below).

## Re-record (one command)

```bash
source Tools/promo-demo/android-env.sh            # JDK 17, SDK, NDK, emulator, ffmpeg on PATH
emulator -avd pixel10pro-131 -no-window -no-boot-anim -no-snapshot -no-audio -gpu host -port 5556 &
python3 Tools/promo-demo/stories/record.py        # both clips; or: record.py before | after
```

`record.py` (needs Pillow + numpy: `python3 -m venv .scratch/venv && .scratch/venv/bin/pip install pillow numpy`):

1. `prepare.py` – regenerates the "stripped" blurred previews (`media/*.mp4.stripped`) from the first
   frame of every story video. Re-run whenever an mp4 is replaced.
2. installs `TMessagesProj_App/build/outputs/apk/afat/debug/app.apk` (`--no-install` to skip; build with
   `./gradlew -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug`).
3. per clip: `device-setup.sh fast|slow` (frozen status bar 10:30 (from the profile's `clock`) / full battery / full signal via
   SystemUI demo mode, Wi-Fi and data off, permissions granted, `debug.tg.promo_demo*` system
   properties, device clock set to the profile's `clock`, profile + avatars + media copied into the
   app's private files dir), cold start of the app in demo mode, wait until the chat list is stable,
   start the emulator's 60 fps recorder, send the `scenario` command so the app plays the gestures of
   `profile.json → autopilot.scenarios.<clip>` itself (synthesized 120 Hz touch events with Material 3
   easing, `PromoDemoAutopilot`), stop, trim by motion detection, encode, verify with ffprobe and
   extract first/last frames.
4. prints the loop-seam check (last frame of clip 2 vs first frame of clip 1), twice: on the raw
   captures (= is the app really back in the launch state) and on the encoded files.

### Loop seam

Clip 2 ends on the chat list in its launch layout (`prepare` pins it before every take, `reset` scrolls
it back at the end; the title row keeps settling sub-pixel for ~2 s, so the clip holds a static tail).
On the raw captures the two seam frames differ by 803 of 3.66 M pixels (sub-pixel title settle, plus
capture noise). Clip 2's last frame is then **replaced by the same lossless frame that opens clip 1**
(`clips/loop-seam.mov`, written by the "before" take) and that frame is encoded in both files as an
intra frame at QP 0 (no B-frames, no rate-control lookahead - with lookahead x264 does not apply the
one-frame zone to the last frame). Two encodes of the same picture still differ by codec noise: last
run 78 pixels over 8 levels, max 12, mean 0.18 - invisible. For a bit-exact seam in After Effects, use
`clips/before-first.png` (or `loop-seam.mov`) as the shared frame.

## Media

* The real story videos live in `Stories Media/` (untouched originals): `F1.mp4` → Emma (first story),
  `fast dog.mp4` → Roberto (the "cheetahs" slot, caption kept for now), `rocket liftoff.mp4` → Penelope.
  `media/f1-car.mp4`, `media/cheetahs.mp4` (first 4 s) and `media/rocket-launch.mp4` are transcoded copies
  (H.264 1080×1920 60 fps, CRF 18) the demo plays; `prepare.py` makes the blurred previews from their first
  frames. To swap a video: replace the copy (or edit `stories[].path` / `duration` in `profile.json`) and
  re-record - no rebuild.
* Story captions, chat names, messages, times, unread counts: `profile.json`. Story order in the header is
  decided by the app (live → unread → Premium users → newest first); `storyOrder` only documents it and
  the `time` of each story is chosen so that order holds (Emma is Premium, so she is first). Eight
  authors have stories; only the first three are opened, the other five (`media/extra-*.mp4`, 6 s stills
  made from the iOS demo photos) just fill the header.
* Avatars: `avatars/*.jpg`, copied from the iOS App Store demo profile so both platforms match.

## Another language

1. Copy `profile.json` to `profile.<lang>.json` and translate the strings (names, messages, captions).
   Nothing in the demo code contains text.
2. Set `"appLanguage": "<code>"` for one of the app's built-in languages, or point `"languageFile"` at
   a Telegram language-pack XML (the same format the app imports from a chat) placed in this folder –
   that is how the 20 translated packs get in without network.
3. `record.py --profile Tools/promo-demo/stories/profile.<lang>.json`

The device locale stays English (status bar/time format are frozen anyway); the app applies the
profile's language at startup through `LocaleController`.

## Tuning

* `autopilot.scenarios.*`: `at` (ms from scenario start); `swipe` from/to as screen fractions,
  `durationMs`, `easing` (`emphasized` = Material 3 emphasized path, default; `emphasizedDecelerate`,
  `emphasizedAccelerate`, `standard`, `linear`), optional `holdMs` (finger rests before lifting); `tap` at
  `from` (stories are advanced by a tap on the right two thirds of the screen); `command reset` scrolls the
  chat list back into its launch state; `end` closes the take.
* `transition`: story-to-story transition in demo mode - `durationMs` (500) and `easing` (`emphasized` =
  the Material 3 emphasized path `M0,0 C0.05,0 0.133,0.06 0.167,0.4 C0.208,0.82 0.25,1 1,1` as a
  `PathInterpolator`). It drives the viewer pager's settle scroller, so the app's own cube transition runs
  with that curve; scaled 5× during capture like everything else.
  `launchHoldMs` / `tailHoldMs` are the idle frames kept before the first motion and after the scenario end.
* `network.shimmer`: slow-mode loading shimmer, `fadeInMs` (app default 500), `speed` (app default 1.3)
  and `repeat` (cycle length in parent widths; the band is on screen only while the cycle progress is
  below 0.5, so the app's 1.2 leaves it off-screen for most of every cycle and 0.48 keeps it sweeping
  continuously, one pass per `repeat·1200/speed` ms = 480 ms); each story restarts the sweep from the left
  edge. The segment bar's buffering pulse (±13 levels on the thin line) runs at the same scaled rate.
* Timing check (always on): for every `command advance` step the delivered clip must show the story switch
  (viewer header changes) within 0.4 s after `at + launchHoldMs`; the measured times are printed
  (`timing: advance scheduled 2.35s, header switches at 2.45s`). It catches a stretched or shifted
  timeline, which happened once: ffmpeg had resampled the ~46 fps capture to 60 fps before frames were
  addressed by index, so everything in the clip ran ~1.3× slower than in the app.
* Story videos play at `1/timeScale` speed during the take (`StoryViewer.setSpeed` is pinned in demo
  mode because the viewer resets it to 1× on every open; the player runs on its video clock), so the
  sped-up clip plays them at natural speed. `speed_check.py clips/stories-after.mp4` verifies it on the
  delivered clip from the viewer's progress line (the player's own position): last run 1.005× / 1.006× /
  1.006× for Emma / Roberto / Penelope (median residual 1–2 ms).
* In clip 2 the videos play from the first frame of the open animation and of every transition, on both
  cube faces (the app's own gates - player requested only at 90 % of the open, a frozen hardware layer
  during open/close, one player that leaves the outgoing page at a switch - are bypassed in demo mode with
  a second player/texture for the outgoing story; stories render into a TextureView). `speed_check.py` prints when each story's
  playback started relative to its scheduled switch.
* `capture.loadingMotion`: acceptance check for clip 1 - from `fromMs` to the end the story area must keep
  changing between consecutive frames (per-frame mean abs difference, 10th percentile ≥ `minMeanDiff`);
  the numbers are printed with every take.
* `clock`: the demo's date and time; the emulator clock is set to it before every take so "today at …",
  weekday names and "X minutes ago" never depend on when you record. Stories must be ≥ 1 h older than it
  to read "today at H:MM" (younger ones read "N minutes ago").
* `theme.base` is a built-in theme key (`Dark Blue` = the app's dark theme with a dark-blue background),
  `theme.accent` an optional accent colour applied on top.
* `network.mode` defaults; `record.py` forces `slow` for clip 1 and `fast` for clip 2.
* Chat-list gestures: one continuous pull of ≥ 560 dp from the list expands the header (the first
  129 dp are damped ×0.3) and overscrolls ≥ 90 dp into the first story; horizontal swipes inside the
  viewer switch stories; a swipe down closes it.

## Last run (2026-10-28, afternoon takes)

| | before | after |
|---|---|---|
| raw take (5× slow motion) | 2608 frames, 47.0 fps, max gap 57 ms | ~3600 frames, 45 fps, max gap 72 ms |
| sped-up stream | 666 frames, 60.0 fps, 0 repeated, max gap 17 ms | 961 frames, 60.0 fps, 0 repeated, max gap 17 ms |
| delivered mp4 | 300 frames = 5.00 s, 60.0 distinct fps, 0 repeated (blackframe 0) | 597 frames = 9.95 s, 60.0 distinct fps, 0 repeated (blackframe 0) |
| story switches (scheduled → seen) | 2.35 → 2.40 s, 3.75 → 3.80 s | 3.15 → 3.20 s, 5.65 → 5.67 s |
| loading motion (1.4 s → end) | min 0.059, p10 0.427, median 1.31 → OK | – |
| video playback speed | – | 1.007× / 1.005× / 1.005× (`speed_check.py`) |
| playback starts (progress line) | – | Emma 0.73 s = first frame of the open animation (viewer settled at 0.95 s); Roberto 3.22 s / Penelope 5.72 s = 40–50 ms after the switch call, i.e. during the cube rotation; no static frame in the story area during either transition or the closing swipe |
| transitions | – | both cube faces play: the outgoing story keeps its current frame and continues (its picture at the switch differs from its first frame by 46 levels on average, as before the switch), the incoming one plays from the first frame of the rotation (second player + texture, see docs) |
| stories on screen | Emma 1.0–2.4 s, Roberto 2.4–3.8 s, Penelope 3.8–5.0 s (settled) | Emma 1.0–3.2 s (2.2 s of video), Roberto 3.2–5.7 s (2.5 s), Penelope 5.7–8.0 s (2.3 s), closed by 8.6 s, chat list back and still from 9.3 s |
| loop seam, app state (lossless frames) | 9914 px > 8 of 3.66 M, all in the title row: a sub-pixel (0 px integer shift) anti-aliasing offset of "Telegram" and the three mini avatars after the scroll-back, static by 9.6 s | |
| loop seam, encoded | 92 px > 8, max 15 (same lossless source frame in both files) | |

`stories-before.mp4` is from the 13:20 take, `stories-after.mp4` from the 16:10 take (same build of the demo
code except the clip-2 playback gates, which clip 1 never reaches).

How the demo mode itself works (isolated state, stubbed network, seeding, hints): `docs/promo-demos-android.md`.
