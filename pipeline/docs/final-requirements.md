# Premium paywall clips — requirements for the final versions (all languages)

Status: v0.2, 2026-11-03 late evening. The feasibility pass is done: `feasibility-ranking.md` (production order and
effort per clip), `shared-infrastructure.md` (what is built once), `assets-needed.md` (every file, §12 = the short
list to ask the user for), `user-decisions.md` (G1–G15 global decisions + per clip). Both generic autopilots exist and
passed their engine tests (`pipeline/clips/_engine_test/`); `handover.md` is the operator manual.

## 1. What a finished clip is

One file per feature × platform × language: `pipeline/clips/<feature>/out/<feature>.<ios|android>.<lang>.mp4`
(`en` first; `<lang>` = the language code used by translations.telegram.org). The raw take and the autopilot log are
delivered beside it (`<name>.raw.mp4`, `<name>.log`), never overwritten by a failed re-take.

| property | requirement |
|---|---|
| picture | 780 × 1170 px exactly (2:3), the **402 pt-wide screen** of the current app scaled 1206 → 780 (×0.6468) |
| window | 402 × 603 pt of the screen: the **top** 603 pt for every feature except `more_upload`, `no_ads`, `animated_emoji`, which show the **bottom** 603 pt (composer / keyboard area). The paywall mock hangs the phone from the top for those three (`PhoneDemoComponent.position = .bottom` on iOS, `VideoScreenPreview.fromTop` on Android) |
| frame rate | 60/1 constant; `nb_frames = duration × 60` exactly; every frame a real captured frame (no interpolation, no repeated frames during motion) |
| duration | the old clip's duration per feature (table in §6), identical for every language of a clip (±0 frames); a clip may only change length if its storyboard's content cannot fit, and then for all languages at once |
| codec | H.264 High @ 5.1, yuv420p, `-bf 0`, `rc-lookahead=0`, CRF 15, `+faststart`, colour tags bt709 / bt709 / bt709, tv range (as the old clips); no audio stream |
| loop | the scenario returns to its exact start state; the measured last-vs-first mean grey difference of the take ≤ 0.5/255 (≤ 200 pixels differing by > 8 levels) and motion in the last 0.4 s < 0.15; the delivered file's last frame is then **bit-identical** to its first (encoded separately as an IDR at QP 0 and joined with the concat demuxer) |
| taps | every user touch is visible: a translucent light-blue ring composited in post by `pipeline/tools/finish_clip.py` from the clip's `taps.json`, in the style measured from the old clips (approach ring grows ≈0.4 s before the touch, contracts to a press disc at the touch-down, release ring fades ≈0.25 s). The apps draw no touch indicator themselves. Drags and long presses use the disc that follows / holds |
| status bar (top window) | iOS: 9:41, full battery, Wi-Fi 3 bars, cellular 4 bars, no carrier text, **the Dynamic Island pill stays** (user decision 2026-11-09; `finish_clip.py --island none` is the default; 4 cellular bars must be visible on frame 0) |
| theme | as the storyboard says per feature (light unless noted); the same theme in every language |
| design | the current apps as built from the provided trees (iOS 13.2 `telegram-ios-master`, Android 13.2.0 `tmessages-beta-private`) in offline demo mode; no mock-ups, no post-production UI |
| content | the storyboard's people, messages, assets and order; the same seed people across clips wherever the storyboard allows; UI strings from the app's own language pack, content strings from the clip's profile |
| naming | feature keys are the server's video keys (`premium_promo` → `videos[<key>]`): see §6 |

## 2. Capture, per platform

### iOS (simulator)
1. Build `release_sim_arm64` with fake codesigning (`Make.py … --codesigningInformationPath build-system/fake-codesigning`;
   the profiles must not be expired — `tools/promo-demo/resign_fake_profiles.py`). Debug builds drop frames at menus and
   sends and are only for iterating.
2. One simulator per clip: `xcrun simctl create "iPhone 18 Pro <feature>" com.apple.CoreSimulator.SimDeviceType.iPhone-18-Pro
   com.apple.CoreSimulator.SimRuntime.iOS-27-0`; locale of the language (`AppleLocale`, `AppleLanguages`,
   `AppleICUForce12HourTime` for en), reboot; status bar override 9:41; appearance per theme.
3. Launch `--wallet-demo --demo-profile <profile.<lang>.json> --demo-strings <lang>.strings --demo-language <lang>
   --demo-script <script.json>` (the generic autopilot `OfflineDemoScriptRunner`, built and tested 2026-11-03; `docs/promo-demos.md` → "Generic script autopilot").
   The script runs an unrecorded warm-up of the same path, positions the start state, logs `positioned`, waits a lead,
   plays the beats on a display-link clock and logs every beat with its actual time.
4. `xcrun simctl io <udid> recordVideo --codec h264` from the `positioned` marker to `done`; the capture is variable
   frame rate (frames only when the screen changes): map 60 fps slots to captured frames by timestamp
   (`-fps_mode passthrough`, never `fps=60`), lead-in and duration from the log.
5. `finish_clip.py finish --region top|bottom --taps taps.json --seam force` → `verify --loop`.

### Android (emulator)
1. Build `:TMessagesProj_App:assembleAfatDebug` with `Tools/promo-demo/arm64-only.init.gradle`
   (`org.telegram.messenger.beta`).
2. AVD `pixel-paywall` (one per project; clone it per clip when recording in parallel): Pixel 10 Pro definition with
   `hw.lcd.width=1206 hw.lcd.height=2622 hw.lcd.density=480` = **402 × 874 dp**, GPU host, 4 vCPU, headless
   (`-no-window -no-boot-anim -no-snapshot -no-audio -gpu host -port 55xx`); `export ANDROID_SERIAL=emulator-55xx`
   before sourcing `android-env.sh`.
3. `device-setup.sh <clip dir>`: profile pushed, clock, status bar demo mode (10:30, Wi-Fi, battery), Wi-Fi/data off,
   animation scales = `capture.timeScale` (5). The emulator cannot deliver 60 real frames per second at this size, so
   every take is shot in **slow motion** (timeScale 5) and sped up with real frames only (`takes.py normalize`): all
   app clocks must follow the time scale (see the Android skill §4–5).
4. Autopilot scenario (`autopilot.scenarios.<name>` in the profile; steps on named targets so translations need no
   coordinates), recorded with `adb emu screenrecord start --fps 60 --bit-rate 10M --time-limit 600`, warm-up first,
   cut from the first gesture after a ≥ 2 s quiet stretch.
5. `takes.py` speed-up → `finish_clip.py finish --region … --taps …` → `verify --loop`. Tap times in `taps.json` are
   clip times (after the speed-up), taken from the autopilot log.

Rules that apply to both: record on a quiet Mac (1-min load < ~10; no other builds or emulators), seed every message
with strictly increasing timestamps, never show one-time tips, never show empty UI (hide empty reaction rows,
collection strips), keep the composer unfocused unless the beat types, pin the status-bar clock, and give animated
things across the loop seam (animated avatars, stickers, emoji statuses) a phase that matches at both ends.

## 3. Verification (every item must pass; a failure is a re-take, not "close enough")

1. `ffprobe -count_frames`: 780×1170, h264 High 5.1, yuv420p, 60/1, exact frame count, no audio, bt709 tags.
2. Per-frame mean luma difference (×1000, 640-wide grey copy): no hold in motion (a frame ≤ 10 between two ≥ 30, or
   < 20 between two > 100) and no frame identical to its predecessor during motion. Content-paced steps (a glyph
   settling, a selection knob snapping, 30 fps tab icons) are not holds — look at the frames before blaming.
3. Loop seam as in §1; `finish_clip.py verify --loop` prints the measure; the delivered file's first and last frames
   decode to identical pixels.
4. Status bar (top window): clock and icons identical on every frame; Android shows exactly clock + Wi-Fi + battery.
5. Beats: the autopilot log's actual beat times vs the storyboard's onsets within ±6 frames; for a translated clip,
   within ±2 frames of its English version except where typing length differs (then the storyboard's timing rule).
6. Taps: a ring at every touch in the storyboard, centred on the control's live position (not a hard-coded pixel),
   gone before the next static hold; none during the loop hold.
7. Contact sheet (every 15th frame, labelled) reviewed by eye for stray UI (tips, "Updating…", connection pills,
   pending clocks on sent messages, keyboard suggestions, empty rows).
8. Translations: first frame, longest string frames and RTL layout reviewed; no English fallback string visible
   (the `.strings`/pack must contain every key the clip shows).

## 4. Localization process

- UI strings come from the app: iOS `--demo-strings <lang>.strings` (the iOS export of the language from
  translations.telegram.org; missing keys fall back to English, so the export must be complete for the keys on
  screen) plus the simulator locale; Android `"languageFile": "<lang>.xml"` (the Android export) or `"appLanguage"`
  for a bundled language (may lack the newest strings).
- Content strings (names, messages, folder names, bios, business texts) are per-language profile files
  `profile.<lang>.json`, translated from `profile.en.json`; every reference to a renamed person is updated too.
- The script is the same for every language; only text targets (a typed reply, a selected word) are translated.
- Longer strings change layout, not timing (no typing) — except clips that type: their roll-in keeps the per-glyph
  stagger, so the beat after the typing moves by the length difference (documented per clip in `script.json`).
- RTL languages (ar, fa): mirrored layout; check every tap target's live position and the crop window.
- Languages: the list the user supplies (decision G11; the previous blog clips used 20).

## 5. Folder layout and hand-over

```
pipeline/
  README.md
  docs/           this file, feasibility-ranking.md, shared-infrastructure.md, assets-needed.md, user-decisions.md
  storyboards/    <feature>.md — frame-exact storyboard of the old iOS + Android clip (source of truth)
  tools/          finish_clip.py (+README), helpers
  clips/<feature>/
      plan.md             remake plan: presence in both apps, gates, seeding, script, assets, feasibility, skeptic review
      profile.ios.json    seed data (English); profile.ios.<lang>.json per language
      profile.android.json
      script.json         platform-neutral beats; the per-platform autopilot inputs derive from it
      taps.json           tap overlay input for finish_clip.py
      out/                delivered clips, raw takes, logs
```

Production order and effort per clip: `feasibility-ranking.md`. Shared work to do
once (generic iOS autopilot, seeder gaps, demo overlays for the old clips' post effects, the 402 dp AVD): `shared-infrastructure.md`.

## 6. Per-feature table (from the old clips; the remake keeps the duration and the window)

Seam = mean grey difference between the old clip's first and last frame (0–255): ≤ 0.5 looped cleanly already;
larger values are old clips whose loop was never perfect — the remake must loop anyway.

| feature | region | iOS frames (duration) | old iOS size | old iOS seam | Android frames (duration) | old Android size | old Android seam |
|---|---|---|---|---|---|---|---|
| `advanced_chat_management` | top | 285 (4.75 s) | 1170×1754 | 0.75 | 285 (4.75 s) | 720×1072 | 0.34 |
| `ai_compose` | top | 1170 (19.50 s) | 720×1070 | 2.07 | 1170 (19.50 s) | 720×1070 | 1.98 |
| `animated_emoji` | bottom | 600 (10.00 s) | 780×1170 | 1.92 | 600 (10.00 s) | 720×1074 | 1.30 |
| `animated_userpics` | top | 480 (8.00 s) | 1170×1754 | 1.30 | 480 (8.00 s) | 720×1074 | 2.73 |
| `away_message` | top | 270 (4.50 s) | 720×1070 | 1.02 | 270 (4.50 s) | 720×1070 | 1.03 |
| `business_bots` | top | 451 (7.52 s) | 1178×1752 | 1.99 | 451 (7.52 s) | 1178×1752 | 0.80 |
| `business_hours` | top | 210 (3.50 s) | 720×1070 | 0.21 | 210 (3.50 s) | 720×1070 | 0.12 |
| `business_intro` | top | 540 (9.00 s) | 720×1070 | 1.32 | 540 (9.00 s) | 720×1070 | 1.35 |
| `business_links` | top | 540 (9.00 s) | 1178×1752 | 9.13 | 540 (9.00 s) | 1178×1752 | 7.63 |
| `business_location` | top | 210 (3.50 s) | 720×1070 | 0.27 | 210 (3.50 s) | 720×1070 | 0.24 |
| `effects` | top | 1080 (18.00 s) | 1178×1752 | 2.81 | 1080 (18.00 s) | 1178×1752 | 3.72 |
| `emoji_status` | top | 1201 (20.02 s) | 780×1170 | 0.76 | 1170 (19.50 s) | 720×1074 | 0.90 |
| `faster_download` | top | 540 (9.00 s) | 1170×1754 | 2.47 | 540 (9.00 s) | 720×1074 | 2.94 |
| `folder_tags` | top | 210 (3.50 s) | 720×1070 | 0.02 | 210 (3.50 s) | 720×1070 | 0.07 |
| `gifts` | top | 1140 (19.00 s) | 720×1070 | 0.98 | 1140 (19.00 s) | 720×1070 | 0.37 |
| `greeting_message` | top | 270 (4.50 s) | 720×1070 | 1.03 | 270 (4.50 s) | 720×1070 | 1.04 |
| `infinite_reactions` | top | 990 (16.50 s) | 1170×1754 | 5.88 | 1260 (21.00 s) | 1176×1754 | 4.57 |
| `last_seen` | top | 990 (16.50 s) | 720×1070 | 2.01 | 990 (16.50 s) | 720×1074 | 0.88 |
| `message_privacy` | top | 990 (16.50 s) | 720×1070 | 2.14 | 990 (16.50 s) | 720×1070 | 1.35 |
| `message_privacy_legacy` | top | 630 (10.50 s) | 720×1070 | 1.92 | 630 (10.50 s) | 720×1074 | 1.80 |
| `more_upload` | bottom | 390 (6.50 s) | 1170×1754 | 2.57 | 390 (6.50 s) | 720×1074 | 2.35 |
| `no_ads` | bottom | 280 (4.67 s) | 1170×1754 | 7.32 | 280 (4.67 s) | 720×1074 | 6.25 |
| `peer_colors` | top | 420 (7.00 s) | 1178×1752 | 3.26 | 420 (7.00 s) | 1178×1752 | 3.31 |
| `pm_noforwards` | top | 780 (13.00 s) | 720×1070 | 3.89 | 780 (13.00 s) | 720×1070 | 3.41 |
| `profile_badge` | top | 300 (5.00 s) | 1170×1754 | 1.64 | 299 (4.98 s) | 720×1074 | 2.97 |
| `quick_replies` | top | 600 (10.00 s) | 720×1070 | 1.43 | 600 (10.00 s) | 720×1070 | 1.37 |
| `rich_formatting` | top | 840 (14.00 s) | 720×1070 | 1.41 | 840 (14.00 s) | 720×1070 | 1.36 |
| `saved_tags` | top | 601 (10.02 s) | 1178×1752 | 1.29 | 601 (10.02 s) | 720×1074 | 0.32 |
| `todo` | top | 600 (10.00 s) | 720×1070 | 2.66 | 600 (10.00 s) | 720×1070 | 3.11 |
| `translations` | top | 540 (9.00 s) | 1178×1752 | 3.44 | 540 (9.00 s) | 720×1074 | 2.96 |
| `voice_to_text` | top | 660 (11.00 s) | 720×1080 | 3.62 | 660 (11.00 s) | 720×1074 | 3.36 |
| `wallpapers` | top | 930 (15.50 s) | 720×1070 | 3.65 | 870 (14.50 s) | 720×1074 | 2.00 |

Where the two platforms' old clips differ in length (`emoji_status`, `infinite_reactions`, `profile_badge`,
`wallpapers`), the remake keeps each platform's own length unless the storyboard recommends aligning them (decision G9 in `user-decisions.md`: advanced_chat_management 6.00 s on both, infinite_reactions Android aligned to 16.5 s, profile_badge 300 frames on both, wallpapers kept). `message_privacy_legacy` is the variant served to older clients; it is
remade only if the server still serves it (decision G10).

## 7. Geometry reference

- iPhone 18 Pro simulator: 1206 × 2622 px = 402 × 874 pt @3×. Top window = rows 0…1808 px (603 pt); bottom window =
  rows 813…2621 px.
- Android AVD `pixel-paywall`: 1206 × 2622 px @ 480 dpi = 402 × 874 dp; the same windows.
- Output scale 780/1206 = 0.6468; 1809 × 0.6468 = 1170.1 → 1170 (Lanczos, after compositing the tap overlay).
- The paywall renders the video in a 238 × 354 "phone-point" window of a 262 × 539 phone mock (iOS
  `PhoneDemoComponent`, hint 1170×1754); Android fits it by aspect 0.671 (`VideoScreenPreview`). Nothing in the
  clip may rely on the pixels outside the 2:3 window.
