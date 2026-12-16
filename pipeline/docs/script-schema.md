# Clip script schema (v1) — shared by the iOS and Android autopilots

One `script.json` per clip describes the take platform-neutrally; each app's autopilot executes it in demo mode and
logs what it did. The finishing tool reads the resulting `taps.json`. Times are clip seconds at 60 fps (frame = t×60),
counted from the first frame of the delivered clip (t = 0 is the start state already on screen).

```json
{
  "feature": "business_hours",
  "region": "top",                      // top | bottom — which 603 pt window of the screen the clip keeps
  "duration": 3.5,                      // seconds; the old clip's length
  "theme": "light",                     // light | dark
  "language": "en",
  "start": { "screen": "profile", "peer": "Sweet Bakery", "scroll": "infoBlockUnderNavBar" },
  "lead": 0.5,                          // seconds of static hold before t = 0 (recorded, cut away by the finisher)
  "tail": 0.5,                          // seconds of static hold after the last beat (the loop hold is inside duration)
  "warmup": true,                       // play the whole path once unrecorded, then reset to start
  "beats": [
    { "t": 0.50, "action": "tap", "target": "profile.row:BusinessHours.chevron", "note": "expand the hours" },
    { "t": 2.50, "action": "tap", "target": "profile.row:BusinessHours.chevron", "hidden": true, "note": "collapse; old clip showed no ring here" }
  ]
}
```

## Actions

| action | fields | meaning |
|---|---|---|
| `tap` | `target` or `x,y` (pt), `hidden` | a tap: finger down at `t`, up after ~0.08 s. Logged for the overlay unless `hidden` |
| `longPress` | `target`/`x,y`, `hold` (s) | finger down at `t`, held `hold` s, then released; drives the app's real long-press recognizers (context menu, message select) |
| `drag` | `from` (target or pt), `to` (target or pt), `duration`, `easing` | a finger drag (scrolls, swipes, knobs); the disc follows |
| `scroll` | `target` (a list), `by` (pt, +down), `duration` | a programmatic smooth scroll with the app's own curve (no finger shown) |
| `type` | `text`, `rollIn` (bool), `stagger` (s/glyph) | sets the composer text at once and rolls the glyphs in (iOS `OfflineDemoRollInTextView` look); composer stays unfocused, no keyboard |
| `open` | `screen`, `peer`/`params` | programmatic navigation (push a chat, a profile, a settings page) without a visible tap — for setup beats only |
| `back` | — | the navigation bar's back control, with a visible tap (use `tap` on `nav.back` when the ring must show) |
| `wait` | — | no-op marker (a hold the storyboard names) |
| `effect` | `name`, `params`, `until` | a demo-only overlay the old clip did in post (e.g. `dimHighlight` for folder_tags); each effect is documented in the clip's plan |
| `command` | `name`, `params` | an app-specific hook (e.g. `confirmSentMessages`, `playSticker`, `setNetworkOnline`) |
| `end` | — | the recording stop marker (t = duration + tail) |

Every beat may carry `note`. The autopilot logs each beat as `{"beat": i, "scheduled": t, "actual": t', "x", "y"}` in
clip time, and writes `taps.json` (`{"screen_width_pt": 402, "taps": [{"t", "x", "y", "kind", "hold"?, "to"?, "duration"?}]}`)
from the non-hidden finger beats, using the ACTUAL touch time and the control's live position.

## Targets

`<screen>.<element>[:<label>][.<part>][[index]]` — resolved live on the main thread when the beat fires, in any
window (sheets, context menus, popovers), so translations need no coordinates:

- `chatList.row:<title>` · `chatList.folder:<name>` · `chatList.newMessage` · `chatList.search`
- `chat.message[<n>]` (n from the bottom, 0 = newest) · `chat.message:<text prefix>` · `chat.message[n].reactionButton:<emoji>`
- `composer.input` · `composer.send` · `composer.attach` · `composer.sticker` · `composer.emoji` · `composer.mic`
- `contextMenu.item:<title>` · `reactions.item:<emoji>` · `reactions.expand`
- `nav.back` · `nav.title` · `nav.button:<label>` · `nav.avatar`
- `profile.row:<title>` (`.chevron`, `.value`) · `profile.tab:<name>` · `profile.avatar` · `profile.action:<label>`
- `settings.row:<title>` · `sheet.button:<label>` · `sheet.row:<title>` · `alert.button:<label>` · `keyboard.key:<glyph>`
- any `x,y` in pt of the full 402×874 screen as a fallback (flagged in the plan as layout-dependent)

Each autopilot keeps its own registry of named accessors; a missing name fails the take loudly (never silently).

## Android implementation (`tmessages-beta-private`, 13.2.0: `org.telegram.messenger.promodemo.PromoDemoScript`)

Run: `Tools/promo-demo/paywall/record_android.py <clip dir> [--profile profile.android.json] [--lang xx]` in the Android
tree (`export ANDROID_SERIAL=emulator-5560` first; details and the target registry in the tree's
`docs/promo-demos-android.md`, "Generic script autopilot"). The profile names the script (`"script": "script.json"`);
the whole clip folder is pushed to the emulator except `out/`.

Deviations from and additions to the schema above:

- **Time base.** The take is shot in slow motion (`capture.timeScale`, 5): a beat at `t` runs `t × timeScale` real
  seconds after `t0`, `actual` in the log is real time since t0 divided by the time scale (clip seconds), `lead`,
  `tail`, `duration`, `hold`, `duration` of drags/scrolls and `until` are clip seconds and are scaled. `positioned`
  is the uptime at which the app draws a 100 ms black flash (the recording's time anchor, inside the lead); the
  wrapper cuts the intermediate from `flash + lead × timeScale`, so frame 0 of the intermediate is t = 0 of the
  script and the beat times need no further offset. `done` is logged at `duration + tail`.
- **Press timing: convention (a), real-time timeouts.** Android's tap and long-press timeouts are not scaled, so a
  `tap` keeps the finger down 80 ms real whatever the time scale (`tapMs` in the script), and a `longPress` lands at
  `t` and fires its recognizer 0.4 s real later = 0.4 / timeScale clip seconds (0.08 s at 5x); `hold` is clip seconds
  and must exceed that. A `drag` crosses the touch slop in its first sample (`"slop": false` to disable, for a handle
  that must not jump) and may rest at its end for `holdEnd` seconds. `taps.json` carries the script's `hold`/`duration`.
- **Targets** are resolved on the app's own views in any window (popups, sheets, alerts registered by their show/dismiss).
  Labels match any text-bearing view of a row or button, case-insensitively; a label may be an Android string key
  (`contextMenu.item:@Reply`, `chatList.folder:@FilterAllChats`), resolved through the app's localization, so the
  script stays language-neutral. `composer.sticker` = `composer.emoji` (Android has one panel button).
  `keyboard.key:<glyph>` is not available (the emulator has a hardware keyboard, no soft keyboard is ever on screen).
  `profile.action:<label>` also accepts the key names message, notification, call, video, gift, share, … .
  `x,y` are dp of the 402x874 screen (density 3). Logged `x`/`y` are screen dp from the control's live position,
  including a popup window's own offset.
- **`type`** sets the composer text at once through the field's own text watcher (emoji spans, the send button
  appears) and rolls the glyphs in with per-glyph spans: 0.42 s each, `stagger` 0.042 s, rise 0.6 line heights, fade
  over the first 60 %, a 5 dp blur over the first 80 % (`BlurMaskFilter`); spaces take a beat; an emoji fades but does
  not rise (replacement spans ignore the baseline shift). The composer is never focused, no caret, no keyboard.
- **`scroll`** uses `RecyclerView.smoothScrollBy` with the app's own curve (no finger): `target` names the list
  (`chatList`, `chat`, `profile`, `settings`, `sheet`, `reactions`), `by` dp (+down), `duration` clip seconds or the
  app's distance-based duration when absent.
- **`open`**: `chatList` (back to the root; `folder`), `chat`/`profile` (pushed without animation for `peer`; the
  seeded name, or `me`), `settings` (the Settings tab; `params.page` = a fragment class under `org.telegram.ui` pushed
  on top). `start` uses the same navigation; `start.scroll` is a number of dp or `"top"` (the iOS names are not
  implemented and fail loudly).
- **`back`** is a real tap on the action bar's back button (its press state shows; not in taps.json), or
  `onBackPressed` when the screen has none.
- **`command` registry**: `confirmSentMessages` (a sent text message is held with its clock until this; or
  `"autoConfirm": <clip s>` at the script's top level confirms every send by itself), `logGeometry` (the screen, its
  lists' offsets and first/last rows, the newest message cell), `clearSelection`, `closePopups`, `pinChatList`,
  `quietComposer`. **`effect` registry**: `dimHighlight` (`target` or `rect` [x,y,w,h] dp, `w`, `h`, `radius`,
  `alpha`, `fade`; ends at `until`). Unknown names fail the take.
- **Warm-up** (`warmup: true`) plays every beat once unrecorded at the take's pace, then resets: popups and dialogs
  dismissed, held sends confirmed and every message sent during the warm-up deleted (the chat list preview is the
  seeded one again), drafts cleared, every screen above the main tabs removed, the chat list pinned into its launch
  layout, the start screen opened again. Not restored: unread counters a chat open consumed, reactions, toggled
  settings — seed such clips so the warm-up leaves nothing behind, or use `warmup: false`.
- **Outputs** in `<clip dir>/out/<feature>.android.<lang>.*`: `.raw.webm`, `.cut.mov` (lossless constant-60 fps
  1206x2622 intermediate, duration + tail frames, frame 0 = t 0), `.log`, `.taps.json` (`screen_width_pt` 402),
  `.sheet.png`, `.take.json`, and `.mp4` from `finish_clip.py finish --region … --taps … --frames duration×60`.
- **Status bar**: SystemUI demo mode (10:30, Wi-Fi, battery); the wrapper checks two screenshots before every take
  (exactly two icons on the right, nothing animating) and re-enters demo mode until they pass.
- **Keyboard**: no soft keyboard and no caret during a take (`AndroidUtilities.showKeyboard` is a no-op while a script
  is loaded, the composer's field has `setShowSoftInputOnFocus(false)`); `"keyboard": true` in the script allows it.
- **13.2 message gestures**: a `tap` on `chat.message[n]` opens the message menu (popup with reactions and items), a
  `longPress` selects the message ("1 Selected", a Reply · Forward bar at the bottom); `contextMenu.item:` finds the
  popup's item or the selection bar's button, whichever is on screen.
- **Screen transitions** (`ActionBarLayout`, a real-time clock in the app) are scaled by the time scale in demo mode,
  as `RecyclerView.smoothScrollBy` already was; a chat open/close takes its real 150 ms in the clip.
- **`probe`** (Android extension): `{"action": "probe", "target": "…"}` logs the target's live position (screen dp)
  without a touch; a missing name is logged with what is on screen (rows, texts, actions). Use it to check a new
  screen's names before recording.
- **Seeded histories**: every message of a seeded chat is in the app's DB (not only the dialog's last one), so
  `chat.message[n]` / `chat.message:<prefix>` reach the whole seeded history.
- **Measured** (engine test `pipeline/clips/_engine_test`, 2026-11-03): 8 beats all at +0.00 frames of their
  schedule; speed-up max time shift 0.86 slot, 0 repeated frames, 0 holds in motion on the intermediate and on the
  780x1170 delivery; taps.json 5 touches at the controls' live positions. Known: the finisher's own ring overlay can
  trip its hold test on a tap's landing frame (ring approach frame ≈ hold frame while the app is still), seen once as
  `f30 (40|3|61)` — an overlay artefact, not a capture hold (the intermediate measured 0 there).

## iOS implementation (telegram-ios-master, 2026-11-03)

`submodules/TelegramUI/Sources/OfflineDemoScript.swift` (model), `OfflineDemoTouch.swift` (synthetic touches),
`OfflineDemoTargets.swift` (targets), `OfflineDemoScriptRunner.swift` (the runner); launch arguments
`--wallet-demo --demo-profile <abs> --demo-script <abs script.json> --demo-script-out <abs dir>`; recording wrapper
`tools/promo-demo/paywall/record_ios.sh <clip dir>`; the full description is `docs/promo-demos.md`, "Generic script
autopilot". Deviations and additions to the schema above:

- **Touches are real.** Every finger beat is a fabricated `UITouch` sent through `UIApplication.sendEvent` (KIF
  style), so the app's own recognizers react: `tap` = down at `t`, up 0.08 s later; `longPress` holds `hold`
  (default 0.6); `drag` moves every frame along `easing` and lifts 0.05 s after the last move (the eased end speed is
  zero: no fling). `hold` is also accepted on `tap` (a slower tap).
- **`t` semantics.** The app logs `actual` as the moment the touch-down was sent, in clip seconds from `go + lead`.
  The wrapper finds frame 0 from the first finger beat's visible reaction, so a `taps.json` `t` lands on the frame in
  which the app reacts, as `finish_clip.py` expects.
- **`start`:** `screen` is `chatList` (`folder`), `chat` (`peer`), `profile` (`peer`), `myProfile`, or `settings`;
  an extra `path: ["<row title>", …]` taps (unrecorded) the rows one after another, which is how a settings sub-page
  is reached. `scroll` is a number (points from the top: chat list, profile, settings) or a name: `top`, and for a
  profile `infoBlockUnderNavBar` (the first info section's top edge under the navigation bar). A chat always starts at
  its bottom; `scroll` is ignored there.
- **`open`** takes `screen` + `peer`/`folder` and `params.path`, `params.scroll`, `params.animated` (default true).
- **`back`** taps the real back button, unrecorded unless `"hidden": false`; without a back button it pops/dismisses.
- **`scroll`** needs `target` (`chat.history`, `chatList`, `profile`/`settings`, or any target), `by` (pt, + down),
  `duration` (default 0.5), `easing`; it animates the list's own scroll view and is best effort (the chat history on
  CoreList may not expose one) — scripts should prefer `drag`.
- **`type`** rolls the glyphs in with the quote clip's look (`rollIn` default true, `stagger` default 0.042 s) and
  keeps the composer unfocused; `text` goes into the chat's composer only (no other text fields yet).
- **`effect`**: only `none` is registered; a clip's effect is added to `OfflineDemoScriptRunner.effects` by name.
- **`command`**: `confirmSentMessages`, `setNetworkOnline` (`params.online`), `logGeometry` (`params.label`),
  `dismissOverlays`.
- **`end`**: a marker only; the take ends at `duration + tail` (or 0.5 s after the last beat if that is later).
- **Targets**: all families of the schema except `keyboard.key:<glyph>` (the software keyboard is never shown; the
  take fails on it). `chat.message[n]` counts the *visible* messages from the newest; `chat.message:<prefix>` falls
  back to a substring match. `profile.row:<title>.value` / `.chevron` are exact on the profile's own rows and
  approximated (the row's right edge) on other rows. Extra families: `tabBar.item:<title>`, `chat.history` (for
  `scroll`), and any `<family>.<element>:<label>` resolves by accessibility label.
- **`warmup`** plays the beats at the script's timing, then deletes the messages it sent and clears the composer
  state of the chats it touched before navigating to the start again; it cannot restore an unread badge of a chat it
  opened.
- **Logs**: `<out>/autopilot.log` lines `positioned {…}`, `go {…}`, `beat {"beat", "action", "target", "scheduled",
  "actual", "x", "y", "kind", "hit", "handledMs", "late", …}`, `geometry start|end: …`, `error: …`, `done {…}`;
  `warmup ` prefixes the warm-up pass. Measured on the engine test clip: every beat +1 ms after its schedule.
  `taps.json` as specified, `t` = the actual touch-down time.
- **Recorder handshake**: the app waits up to 10 s after `positioned` for the Darwin notification
  `ph.telegra.demo.scriptGo` before its lead, so the recording is rolling before frame 0 (lead 0.5 s is enough).
- **Theme and language** are applied outside the app: the wrapper sets the simulator appearance from `theme` and
  passes `--demo-strings`/`--demo-language` from its own options; `language` in the script is informational.
