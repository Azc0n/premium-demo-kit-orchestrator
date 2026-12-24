# iOS Simulator

For the continuous workflow, start with [one directed capture](#authoring-one-feature)
or the [stage guide](../../../docs/IOS_ORCHESTRATOR.md). The first example
below uses the separate two-platform pipeline in iOS-only mode.

For both platforms, follow the [root instructions](../../../README.md) and run `./render.sh`. These commands assume the checkout root and an active project virtual environment.

Use Apple silicon, Xcode 27.1, Metal, the iOS 27.2 runtime and the iPhone 18 Pro simulator. Complete Xcode setup first. If `xcrun metal --version` fails, run `xcodebuild -downloadComponent MetalToolchain`. Keep the checkout, `BAZEL_USER_ROOT` and `BAZEL_CACHE` paths free of spaces.

## Capture on iOS alone

```sh
P=pipeline/localize14
python "$P/rebuild.py" prepare --platform ios
python "$P/ios/build_simulator.py"
python "$P/ios/rebuild.py" device --ipa clients/ios/bazel-bin/Telegram/Telegram.ipa
python "$P/ios/rebuild.py" references
python "$P/rebuild.py" run --platform ios --lang de --scene more_upload --decode
```

Use `--jobs 2` on the build step to reduce memory pressure. Keep the Bazel outputs for native reference capture. The first device setup creates a dedicated simulator and records its UUID in `.local/locale14/ios/dev/1`. Pass `--udid` to select an existing disposable simulator on first setup. Keep one slot for the full recording batch.

Keep the simulator running through finishing. If the pipeline reports missed presentations, reduce system load and retry. Check `.local/locale14/ios/input-report.json` for stale inputs and follow the [review procedure](../README.md) for flagged clips.

## Continuous iOS captures

### Authoring one feature

From the root, run `./render.sh --ios effects --check` to validate the assets
and simulate the English warm-up and recording in the Swift scheduler.
Run `./render.sh --ios effects` for the same checks followed by a simulator
build, verified installation on a project simulator, warm-up, capture and
720 × 1080 export at 60 fps. The recorder can repeat a take up to three
times. The simulator stays open. Use the same runtime, device type and
toolchain for comparisons. The plain `./render.sh` command still runs
the original two-platform batch.

Use `./render.sh --ios effects --lang all --check` to validate all localized
scripts, then omit `--check` to capture them. One complete take per locale
lands in `outputs/Localized-iOS/effects/effects-<code>.mp4`. Look alongside
the delivery folder in `effects.reports/` for the selection and diagnostics.
Only scenes with localized scripts for the full catalog can use this mode.
The effects recipe uses the same fixed keyboard image for every locale.

The directed CLI chooses one running project simulator at startup
(lowest active slot, default 1 if none are running). Add `--device 2`
after the scene or language arguments to pin slot 2. `./render.sh --ios all`
runs the English scenes in order under `outputs/Directed-iOS/all/` and
records the results in `recordings.csv`. The iOS wrapper holds a per-user
lock through setup, installation, every capture, retake and export.
Direct recordings with `continuous.py` share that lock. A second recording
waits. Dry runs and `--reuse` do not reserve a device.

For `./render.sh --ios infinite_reactions`, the first expanded menu scrolls
straight to Duck Emoji. The pass through Froggo in Love has no stop or
second gesture. The second message opens its own panel for the long press
on the robot. The 18-second cycle keeps the sticker clock at normal speed.

To scroll a reaction picker to a named pack, set `nativePanel: true` on
the destination `scrollReactionPanel` cue. Use `omit` on any intermediate
catalog stop. The client resolves the pack's section and offset in the
live layout and runs one native scroll with the cue's `move` curve.
Set the selection's `after` to the scroll ID and `settled` to the selection
ID. Its delay is the hold after arrival. Verify one scroll per panel in
both passes and inspect the moving rows in the exported MP4.
The hidden chat adjustment during the extra reaction row retains the
catalog's `historyTravel` samples. Applying another scroll curve to this
layout change can pull the message out of place while it grows.

The export records each native tile selection through its matching
`fadeReactionEffects` command as a `reaction_windows` interval in seconds.
Within that interval, the sampler looks ahead half a second for a repeated
picture that would otherwise leave an earlier update unused. At high picker
speeds it can also match a band of rows when individual points lose track.
All selected pictures come from the same capture in presentation order.
The raw capture gaps remain in the report.

Run `./render.sh --ios animated_emoji` for English first. Review the
English MP4 after each change to the story or motion. Once approved,
add `--lang all` for all 20 languages on one simulator. Each recording uses the
catalog's single localized draft and its original emoji choices. A cue
may adjust timing without adding text, taps, or a second message.

On the 402 pt simulator, turn off **Device → Keyboard → Simulate Hardware
Keyboard** in Device Hub. The composer uses the iOS software keyboard
and Telegram's emoji picker. At the tap the keys slide down while the
picker and its tabs rise from the bottom. On return the picker moves
down and UIKit brings the keys back up. Both keyboard changes run without
layer retiming or screenshots. For live keyboard switches, the chat's
bottom wallpaper edge keeps its variable blur behind the two panels,
including the gap during the switch. Check both directions at full size.
If a localized system keyboard has a different height, use its measured
top in points in `checks.keyboard.topByLanguage`. The Kazakh layout starts
at 568 pt instead of 573 pt on this simulator. Its shorter draft keeps
both emoji on the same line. The exporter checks both landing positions
and the keyboard frame during each recording.

The 540-frame take hides the search field
with a short scroll, selects a smile, opens Froggo in Love from the pack
bar, adds the frog, and sends the message once. The closing keyboard
toggle has no tap marker. Set `deleteOutgoing` on a `slideReset` cue to
replace the history slide with Telegram's deletion of just the outgoing
messages created in this pass. The keyboard starts returning at 6.75 s. Once the
keys and text field settle, the bubble dissolves at the same speed as in
`more_upload`. When the deletion cue uses `"after": "keyboard"`, the
exporter compares its start with UIKit's reported end time
(`keyboard_motion.return_end`). An early deletion triggers a full retake.
The final check waits for `@dust:cleanup`. The large emoji plays three
cycles at its original speed. Compare the end with the start in
`loop_visual`, including the small emoji in the incoming messages.

For scenes that still use a directed `slideReset`, `history_slides` records
the delay before the slide starts and the expected snapshot removal time.
A late start that would cut off the slide triggers a new take.

For a light keyboard over a pastel background, `checks.lightKeyboardRegion`
can specify an interior rectangle in output pixels. Before taps, the
exporter rejects a frame with less than 0.1% dark detail in that region.
This catches empty wallpaper during the switch. For a live keyboard,
set `checks.keyboard.dismiss` to the opening tap's cue ID and `keyRow`
to a rectangle around a row of keys in the output (x, y, width, height).
Before drawing rings, the exporter tracks those keys for half a second.
The row must reach two distinct lower positions and travel at least one
row height. Add `pickerRow` around the pack tabs in their resting position
to check all four movements. Each departing panel must move down and
each arriving panel must rise by at least 80 visible pixels in two or
more steps. This exceeds the 61 px difference in docked heights on the
402 pt device. Two consecutive matches showing a reversal of more than
half a row also fail the check. The `keyboard_motion` report lists the measured positions and
the system's keyboard notices. Check the key labels and picker visually.
Set `top` to the docked keyboard's top in screen points and `return` to the
tap that restores it. The composer keeps that minimum inset until UIKit
reports the new frame. A different keyboard height fails the check.
With `composerIcon` set to the paperclip rectangle at rest, the exporter
also rejects a return that carries the composer below the keyboard dock.

For an in-field send button, keep the native glass feedback. Give the
downstroke time to appear before release. In `animated_emoji` the send tap
begins five frames earlier to keep the catalog release time with a
seven-frame hold. To check the stretch, set
`checks.composerPressGap` to a small rectangle in the wallpaper gap
between the paperclip and the field (x, y, width, height in output pixels).
Use this check for layouts where the two glass surfaces visibly meet on
every send. The exporter measures contrast before the tap markers, from
two frames before each send tap through the next half second. Missing,
repeated or unreleased presses trigger a full retake. See
`composer_presses` for the samples and the first and last pressed frames.

For taps on inline emoji, list the cue IDs in order in `checks.inlineEmoji`.
The client waits for the real attachment after insertion, then mirrors its
animation during flight. Its landing is measured against the final layout,
including any line wrap. Warm-up and capture require one landing per tap
within half a second and one point of the attachment. See `emoji_landings`
in the report. Also review the handoff visually for any duplicate glyphs.

To reproduce the shot on another Mac, use the same checkout including
the client changes. No files from a previous artist's workspace or review
MP4s are needed. Compare the printed `script_sha256` with
`direction.script_sha256` in `outputs/Directed-iOS/effects.json`. This
fingerprint covers the compiled localized script and its checks. Resolved
sticker paths use their catalog-relative names for this comparison. For
`no_ads`, compare runs with the same per-language scroll calibration in
`.local/locale14/ios/channel-travel.json`. The fingerprint does
not cover the simulator, client binary or capture clock. Compare
`beats`, `playback`, `bottom`, `dust`, `loop_visual`, `stalls` and
`judder` as well. A live capture can differ by frames. Review the MP4
when `selection.needs_review` is true. Keep each complete take in
`.local/locale14/ios/directed/takes/en/effects/` for diagnosis.

The export verifies each packet and decoded frame against the 60 Hz clock.
For continuous takes with message effects or native scrolling it compares the motion of nearby real source
pictures, preserving order and the original sync pair. A burst of renders
after a short stall can replace repeated samples only if timestamps increase
and rejoin the clock within 12 ticks, or up to 30 ticks for a transition
immediately after a tap. Recovery stops before the next tap and no picture
can move more than 4.5 ticks during recovery. See `clock.recovered_bursts` and
`clock.motion_resampled`. For alternating early and late samples, see
`clock.recovered_phase_runs`. During a native scroll, the sampler also
compares the travel of moving rows across adjacent updates. When a scroll
repeats a source sample or a confirmed jump skips a recorded picture, the
exporter tries that take again. It looks ahead 500 ms and considers real
pictures within 1.55 ticks of the target inside the affected gesture.
For settings lists the client log supplies the actual start and duration.
If that fails to improve the result, it tries the same lookahead with the
original 0.95-tick bound (`tight_scroll_search`). It accepts a new full
export if the number of jumps and held frames drops
or if the scroll has fewer repeated samples at equal or better motion rank.
Neither loop warnings nor scroll repeats may increase. The winning report
lists any `extended_scrolls` as half-open frame intervals. The output
contains no interpolated pictures.
Review both `judder.events` (motion jumps) and `judder.effect_holds` (brief
pauses between moving frames during playback). Either can trigger a full
retake. During native reaction bursts, a short hold also needs at least
two repeated source slots, a gap in the capture clock and visible motion
on both sides. For longer freezes, `judder.capture_holds` checks repeated source
frames against raw timestamp gaps and visible motion on both sides.
Repeated source slots in a static shot are expected. A regular
output clock alone cannot guarantee motion at every refresh.

Use [the effects recipe](direction/effects.json) as a worked example.

1. Keep input data, localized text, assets and native actions in
   [the catalog](catalog.json). For a new feature, add a unique base key
   with its profile, script and links. Reuse supported targets and actions.
   A new control may need an additional locator or callback in the client.
2. Add `direction/<key>.json` with one matching cue per catalog action.
   Keep the same IDs across locales. Use `settled` with the tap's cue ID
   to wait for its live target. Use `when` for confirmed events and
   `delay` for an intentional reading hold. Use `earliest` to prevent
   a fast device from compressing a beat and `latest` to reject a late cut.
3. Keep coordinated glass, clipping and text animations on the client's
   native transition. Assign a `role` only when short layer animations
   should be retimed. An optional `motion` object overrides the gesture
   track for a named cue. Its base duration is multiplied by the shared
   profile once. For example, the effects scroll uses 0.8 × 1.25 s.
   The effects recipe keeps the original fixed keyboard inside the client.
   Use `checks.keyboardImage` to check its position on each pass. For a
   live keyboard instead, use `systemKeyboard` on the keyboard cue.
   Check its layout with `checks.keyboard` and keep the simulator software
   keyboard enabled. The native keyboard occupies less of the top crop.
   On a scroll view, `params.nativeScroll=true` presents the whole motion
   track through Core Animation while UIKit keeps the real cells loaded.
   Both passes must report its start and duration. Check fast scrolls for
   late-loading rows before reusing this setting in another scene.
4. For a message effect, enable warm-up and run `prerenderEffects`.
   Add `tracksEffect` to the sending gesture or incoming `deliver`.
   Wait for `confirmSentMessages` on an outgoing send, or for the
   incoming delivery itself. Combine that dependency with
   `"settled":"@effect:<message cue>"` to anchor the next hold to playback.
   The recording must find the frames in cache. List the preview tap IDs
   in order in `checks.effectPreviews` to verify that the menu also starts
   each cached 60 Hz preview. See `previews` and `playback` in the report.
   The offline profile with a message effects manifest disables looping
   thumbnails via Telegram's energy settings. Keep the chosen preview
   and chat effects animated. Run locales sequentially on one simulator.
5. To return to a conversation, use `deleteBatch` on `clearChat`.
   Only messages with receipts from this pass can be deleted. Include
   `params.loadedBatch` if a bubble is already just outside the viewport.
   Require all its native snapshots. Use `"when":"cleanup"` and
   `"settled":"@dust:cleanup"` to restore the draft after dissolution.
   Every visible `type` action in a directed scene inherits `typing` from
   [the motion profile](motion_profiles.json), including search, quick
   replies and checklists. Set the text and target. The compiler resolves
   the 4 GB glyph duration, stagger, blur, hint and layout once, after
   localization. It preserves app behavior such as `append` and `filterOnce`.
   To change the spacing between characters, add `"typingStagger":0.018`
   to an individual visible typing cue (seconds per character). This keeps
   the shared renderer and glyph animation. The report checks both passes
   against the resolved interval. Keep changes to other scenes opt-in.
   For native text sends use the scene's optional `textSend` track with
   a base duration and cubic Bézier. The compiler scales the duration
   once. The bubble and the history move on the same curve. Omit the
   layer role on those taps so Telegram can calculate their source positions.
   To show an existing draft on frame zero, use a negative `at` with
   `rollIn=false`. Clearing a field also skips the animation.
   New field adapters must use `OfflineDemoRollInTextView` and report
   the rendered strips through `logTyping`. Each active pass verifies the
   target and timing and rejects a missing, empty or duplicate animation.
6. Set a frame budget, define start and end geometry labels and check
   the last visible message with `checkBottom`. Run the two commands
   above with your key. Inspect the chosen take against the reference
   before applying the same recipe to other languages.

For quick iterations with a prepared checkout and the current build,
use the single-scene command below. Rebuild and install after client changes.
The single-scene command defaults to English. Use `--lang all` with a
localized feature to record every catalog language. Shipping a new feature
in the full matrix also requires its translations and delivery metadata.

### Directed English set

Use the client built from this checkout. The English set has 32 feature names. Each name records a full story, including the screen changes in `last_seen`, `message_privacy` and `message_privacy_legacy`. Pass the base feature name to the recorder.

```sh
P=pipeline/localize14/ios
W=.local/locale14/ios/studio
python "$P/tests/check_scenarios.py" --lang en --directed
python "$P/continuous.py" --directed --scene all --lang en --device 1 \
    --workspace "$W" --capture-codec hevc --retakes 2 --output outputs/English-iOS
```

The full run uses one simulator sequentially. `recordings.csv` tracks completed takes, judder candidates and failures. The command exits with an error after the last feature if any recording failed. To retry one feature, give its name and an output file.

```sh
python "$P/continuous.py" --directed --scene message_privacy --lang en --device 1 \
    --workspace "$W" --capture-codec hevc --retakes 2 \
    --output outputs/English-iOS/message_privacy.mp4
```

The files under `direction/` specify the order, overlaps, interface readiness checks and reading holds. The file upload story uses its existing graph under `timelines/`. A missing graph stops the capture. In each graph, `after` follows a real start plus the duration of a gesture, `overlap` follows its start, and `when` waits for a client event. Fixed anchors keep the pre-roll, sticker phase and recording boundary aligned. The `settled` check waits for a stable target, a quiet transition window (`@idle`), or a ready chat (`@chat`).

The demo client applies the selected curve to eligible short layer animations in each cue's window. Repeating animations and media retain their clocks. The JSON report records layer counts, gestures, navigation and readiness under `direction`. A count of zero means that the cue did not retime any matching layer. The checks reject incomplete gestures, missing receipts and actions outside the clip. Review the MP4 for content and pacing even if the motion detector is clear.

### Checklists

Run `./render.sh --ios todo --check` and then `./render.sh --ios todo` on the same simulator. The [696-frame timeline](direction/todo.json) opens the attachment picker from the paperclip and waits for the glass transition and the Checklist button. The title and five tasks use the shared text animation with the catalog’s delay between letters. Rehearsal loads the animated emoji before recording.

Keep the native tab bounce and the 50 ms press on Send. The authored `historySend` cubic controls the native list insertion. When the picker also opts into `glassDismissalScale`, the glass position, scale, clipping bounds and dimming use that same curve. A dismissal scale of 1 keeps the two durations equal. The compiler applies the shared motion scale once, giving this scene a 400 ms movement. The paperclip stays hidden until the sheet has shrunk. Confirmation follows the movement. An interrupted presentation still uses Telegram’s original reversal springs.

The English recording checks the [movement of both surfaces](checklist_arrival.py) on the final MP4 before selecting a take. Compare their quarter, half and three-quarter positions as well as the final frames. A missed phase, abrupt stop or repeated source frame uses the same three retakes as judder detection. A repeated sample during a stationary press alone does not count as judder. A small timing error can be kept for review if no closer take is available. The comparison only reads frames.

During a glass return the recorder can deliver one update followed by three. If the first of those three lies exactly halfway between display ticks, the export clock can assign it to the earlier tick and keep two updates in each interval. The report lists any such choices under `clock.balanced_midpoints`.

The first check waits for the sent checklist. Each following check waits for the previous service message to be stored, with the original half-second rhythm as the earliest schedule. The client tracks all six message IDs for a single native deletion. The content bubble above the composer remains the checklist while the service rows accumulate. Deletion starts at frame 517. The authored speed of 1.825 becomes the catalog’s 1.46 after the shared 1.25 duration scale. The extra 96 frames let the particles finish. At 8.2 seconds the pug is offscreen. Resetting it to frame 126 there makes the next loop start at phase 30 of its 150-frame cycle. During the 400 ms after a task is typed or checked, the exporter uses the same motion tracking as the article editor to select whole source frames when a row and its emoji update separately.

Compare the export with the English iOS video from Marat’s generator. Supply the original 600-frame MP4 to the check.

```sh
.venv/bin/python pipeline/localize14/ios/tests/check_todo.py outputs/Directed-iOS/todo.mp4 \
  --reference ~/Downloads/ar-be-nl-en/english/iOS/todo.mp4
```

The check reports timing differences on the original 60 Hz clocks. The new handoff deliberately takes longer than the generated reference. Track the sheet’s left edge and the card’s upper corner during travel, then confirm the title, footer and paperclip settle. The test also covers timestamps, all five checkmarks, deletion and the loop seam. Use `--previous-sheet` with a 696-frame export to compare peak sheet speed, or `--previous` with the earlier ten-second export to compare deletion. For regression checks of the older reference-paced version use `--match-timing`. Image measurements assume the English light theme. The client log verifies task IDs, authors and emoji readiness.

### Advanced chat management

Run `./render.sh --ios advanced_chat_management --check` and then
`./render.sh --ios advanced_chat_management` on the same slot. The
[345-frame timeline](direction/advanced_chat_management.json) archives
three chats, swaps All with Family and swaps them back. Both drags use
`select: "none"` to keep All selected and the chat list stationary.
The selected background, glass, shadow and label travel on the same view.
The strip resumes drawing the selection when that view is removed.
The client exports its centre at 60 Hz in `path`, including lift and overshoot.
A one-frame `ringDelayFrames` follows the first visible client update.
The original pickup times are unchanged. After the second drop, the
`restoreList` cue uses `asList` to scroll all rows together under the pinned
archive for 40 frames. The client restores the live order in one transaction
behind that surface. Only the opening uses individual flying cards.

The recorder verifies both saved orders and the three restored rows
during warm-up and recording. The English export check also rejects
a page slide, a detached selection, clipped labels, a mismatched contact
or any returning chat that moves separately from the other rows. It retries
the whole take. For comparison with the generated master,
keep the capture JSON beside the MP4. This command checks the archive
timing, the visible rows and timestamps, and both in-place swaps.

```sh
.venv/bin/python pipeline/localize14/ios/tests/check_advanced_chat_management.py \
  outputs/Directed-iOS/advanced_chat_management.mp4 \
  --reference ~/Downloads/ar-be-nl-en/english/iOS/advanced_chat_management.mp4
```

### Chat wallpapers

Run `./render.sh --ios wallpapers --check` and then `./render.sh --ios wallpapers`.
Both use the [17.5 second timeline](direction/wallpapers.json). The recording
step imports the 12 gallery photos into the project simulator with
`simctl addmedia`. It reuses an intact set on subsequent runs and resumes a
partial import. Existing photos stay in the library. Use a dedicated demo
simulator so unrelated photos never appear in Recents.

The conversation, two theme previews, camera roll, night preview, upload
card and incoming heart run on one client clock. The nine taps follow
the generated iOS master. The selected theme plays a single scale animation
without recentering the strip. One continuous touch moves the live dimmer
from its 70% edge and back. Adjust the two legs in `motion.dim` and
`motion.brighten`. Set `params.keepDown` on a sampled drag and
`params.resumeDrag` on its continuation at the same point to keep the
same touch and ring through a change in direction. The renderer follows
the visible dimmer edge during contact and rejects a missing edge or a
large mismatch. The English check measures the blue ring and the fill
separately in the encoded video and checks both icons for scale jumps.
The effect starts from the actual incoming message. Keep `fire.params.fadeAt`
on the presentation clock if you move the reset.

The recorder checks the selected tower thumbnail before drawing the tap.
It verifies the service card appears before the heart and moves up on
receipt. The exporter selects whole frames of the same take, including
during the sheet transition. The report keeps the original frame indices,
the tap times and any repeated samples.

For the English review, keep the capture report beside the MP4. Compare the
nine taps, caption handoff, dimmer, heart and chat restoration against the
generated reference with the following command.

```sh
.venv/bin/python pipeline/localize14/ios/tests/check_wallpapers.py \
  outputs/Directed-iOS/wallpapers.mp4 \
  --reference ~/Downloads/ar-be-nl-en/english/iOS/wallpapers.mp4
```

### Voice and video transcription

Run `./render.sh --ios voice_to_text --check` and then
`./render.sh --ios voice_to_text` on the same slot. The [English
timeline](direction/voice_to_text.json) starts with the hot sauce photo
and singing duck. Warm-up renders the sticker once. Five 180-frame loops
keep the sticker in phase throughout the 15-second take.

The two incoming media messages use `deliver` with `tracksMessage` so their
dependents wait for storage. The first cue gently enlarges the actual
transcription control. Each `pressControl` tap compresses its live button
while Telegram handles the touch and runs its normal transcription animation.
The long press uses the recorder's own feedback. The recorder checks all
three message IDs and the target of the thumbs-up. Each response waits
118 frames for the native stroke to shrink back to a dot.

The chat uses the Classic theme with a single `chatAccent` and the existing
wallpaper. Omit explicit message fills here so Telegram carries the same
accent to the outgoing play and transcription controls. An explicit fill
would cause the client to derive another hue. Keep native inactive waveform
opacity. The English comparison samples the solid interiors of both play
buttons before, during and after transcription and during the reaction.

The round message uses the original 79-frame Lane file. During this offline
preview only, the client's video player runs at 0.4× to avoid a restart
during transcription. The reaction chip plays the original activation TGS
without changing its keyframes. Its empty surrounding effect prevents a
duplicate thumb over the avatar. Native deletion removes the three new
messages together, leaving the original photo and sticker.

With `checks.directCapture`, the exporter uses only source timestamps for
60 Hz frame selection, crops and encodes the recording. If a slot would reuse
a frame, the clock can instead take an unused source picture within 12.5 ms
of the target timestamp. The report lists these slots under
`clock.retained_direct_updates`. The exporter skips motion-based selection
and rejects export artwork. It draws the shared indicators at all three
transcription taps and throughout the microphone hold using the recorded
touch positions and times. Use `--reuse --no-rings` for a clean comparison
from the same source frames. The judder detector checks the original
pixels underneath each indicator.

Check the three visible strokes against the native progress curve using
the tap positions and release times in the adjacent JSON report.

```sh
.venv/bin/python pipeline/localize14/ios/tests/check_voice_progress.py \
  outputs/Directed-iOS/voice_to_text.mp4
```

Compare the English message order, text and loop against the generated iOS
reference. This check also measures the live control feedback, the motion
inside the round video and the change in the thumb silhouette. Keep the
capture JSON next to the MP4.

```sh
.venv/bin/python pipeline/localize14/ios/tests/check_voice_to_text.py \
  outputs/Directed-iOS/voice_to_text.mp4 \
  --reference ~/Downloads/ar-be-nl-en/english/iOS/voice_to_text.mp4
```

### Whole-chat translation

Use `./render.sh --ios translations --check` and then `./render.sh --ios translations`.
The [English timeline](direction/translations.json) follows the generated iOS clip.
Two continuous history scrolls show the Ukrainian article and its translation.
An actual incoming message triggers the banner during the return scroll. The tap
opens the Chinese group, where a third scroll positions the question and reply.
The translate bar, menu and language rows must settle before their taps.
The English interface selects Arabic in the story. Keep the native submenu
transition intact so its growing bounds stay aligned with the title. Start
the original dragon sticker on the client's render server during the push.
Warm-up caches all 180 frames for playback at 60 Hz. The recorded attachment
time and the return command delimit the `sticker_windows` interval. The sampler
compares whole recorded frames while the menu and sticker update on different
ticks. A review event or repeated source frame in that interval can trigger
a full retake within the existing three-retry limit.

During the switch, the offline client keeps the last translation in the message
and reply quote while Telegram loads the new text. The native ink animation
runs over that layout. Reset the covered channel before navigating back.
The recorder verifies the original chat geometry, then checks the header,
translation bar and post separately at the loop boundary.

Compare the finished English export with the generated 540-frame reference
on their original 60 Hz clocks. The check follows visible text, the notification,
both menu levels and the quote in all three languages. It also checks for a
flash of the original Chinese during the switch from English to Arabic.

```sh
.venv/bin/python pipeline/localize14/ios/tests/check_translations.py \
  outputs/Directed-iOS/translations.mp4 \
  --reference ~/Downloads/ar-be-nl-en/english/iOS/translations.mp4
```

### Saved Messages tags

Run `./render.sh --ios saved_tags --check` and then `./render.sh --ios saved_tags` on the same simulator. The [601-frame timeline](direction/saved_tags.json) opens Saved Messages and long-presses the anniversary reminder. Rehearsal dismisses the menu so the message starts untagged. During recording a single ✅ flies from the menu to the reminder. Search opens without focusing the field. The strip moves once to the key, then two taps on ✅ filter the list and clear the filter before returning to Chats.

In the apply cue, `reactionFlightFrames` controls the selected reaction's arc and `menuFrames` controls the menu dismissal. The demo measures the reaction before layout changes, subtracts the closing bar’s motion from its local arc and lets Telegram reveal the inline icon on landing. The current flight takes 30 frames. The menu closes over the first 23. The two emoji renderers have different insets. Adjust `landingScale` to match their visible checkmark widths. The native Search placeholder fades during the change of token.

Adjust the horizontal motion in `motion.browse.move`. The client measures the destination chip and gives Core Animation the entire offset curve. The first filter waits for the strip to settle. With `nativeFilter`, the compiler replaces each catalog crossfade command with `observeTagFilter`. It measures the live chip and preserves the original touch. Keep at least 0.2 seconds between measurement and tap.

The demo selects Telegram’s `ListViewImpl` for this Saved Messages history. Its `AnimateFullTransition` implementation animates individual rows and date headers and keeps a visible message as the scroll anchor. The default CoreList backend ignores this flag. The direction profile adjusts playback speed on the list’s own animations, preserving their curves and callbacks. The directed path takes no history snapshot. Both passes log filter transactions and native layer activity.

For the English version, run `python pipeline/localize14/ios/tests/check_saved_tags.py outputs/Directed-iOS/saved_tags.mp4 /path/to/english/reference.mp4`. It checks presentation times, measures travel of the green checkmark and locates the selected filter in the search bar and tag strip. In the export, it also checks the takeoff, the visible checkmark at landing and the Search label during both taps. The check compares each settled history with its counterpart on return, checks the anniversary reminder and flags abrupt changes or blank frames. These measurements assume the English light theme. Inspect the flight and both changes of list in the video as well.

### Rich Formatting

Run `./render.sh --ios rich_formatting --check` and then `./render.sh --ios rich_formatting` on the same simulator. The [14-second timeline](direction/rich_formatting.json) starts and ends on the same post in Traveling Devs. The demo uses that post as the source of the localized sections, two photos and prefilled tables. It types the introduction in the composer, selects the title in the editor and applies Heading.

Set the six press lengths in `motion` and the lift of each control in `controlPressScale`. The glass field and Send button use their own press recognizers. Only the touched segment of the toolbar moves. On release the editor measures the title before and after the format change.

In the media cue, `headingDuration` sets the total reflow time in seconds. Set `checks.article.headingFrames` to the corresponding number of frames at 60 fps. The title grows and wraps over 28 frames. Its horizontal movement and width use the same cubic Bézier curve, `headingCurve`, to keep the first word anchored. `headingBlend` controls how long the typefaces overlap in seconds. The title changes in three frames and the lead turns italic in five. Both passes check every press and require the transition to finish before the photo tap.

During export, the clock uses the recorded start of the heading transition and the editor's scroll interval to track vertical text movement. When the rows move together, their measured travel takes priority over contrast changes from the new font. For the editor and menu transitions, the clock looks at the first 400 ms after release. It selects whole source frames in order. A separate check tracks the first line on screen and rejects missing text or an abrupt swap.

The attachment tap launches the Dubai photo. The editor measures the full document during rehearsal and uses that destination on one Core Animation scroll during capture. Keep `finalAt` after the last block insertion. On the table tap, `tableDuration` controls the expanding mask on the live cells. Its centre accounts for the running scroll. The studio video used refraction in post. This version animates scale and clipping in the editor.

The `@articleEnd` check waits for the scroll to finish and the Send control to settle. The ring marks touch-down, then `richEditorSend` invokes the action once on release. In offline demo mode this clears the draft and dismisses the editor without posting a second copy. The `@articleClosed` check verifies the empty input and the return to the channel. The export checks the original post ID, final geometry and the photo and table animations in both passes. See `article` in the output report.

To compare scroll timing, run `python pipeline/localize14/ios/tests/check_rich_formatting.py outputs/Directed-iOS/rich_formatting.mp4 /path/to/english/reference.mp4`. This measures relative travel in the finished videos, scales both to the same resolution for analysis and reports uncertain matches separately. Inspect the heading, table entrance and toolbar at full size.

### Quick Replies

Run `./render.sh --ios quick_replies --check` and then `./render.sh --ios quick_replies` on the same simulator. The [ten-second timeline](direction/quick_replies.json) uses the catalog conversation, shortcut list and photo. The composer stays visible without a keyboard, as in the English reference. A single drag browses the list. Adjust its curve in `motion.browse` and the interval between letters in `filter.typingStagger`. The client filters the list once at the end of the word.

Use `tracksMessage` with `messageCount` on a `quickReplies.row:/…` tap or an incoming `injectMessage` cue. These actions insert messages directly into chat history. A dependent `when` waits for the client to report the new IDs. Add `checkBottom` to verify that the latest message is visible above the composer. For ordinary sends through the pending queue, keep using `sends` and `confirmSentMessages`.

Check `messages` in the output report for the reservation reply, Evelyn's question and the photo, in that order. The return replaces the catalog's `slideReset` with one native deletion of those three IDs. Keep the final `@dust:cleanup` check and the original chat geometry at both ends of the loop.

Keep the drawer, input and chat on Telegram's native transition during each selection. Assigning a separate motion profile to the two taps can move the input sideways. The last letters are typed while the list is at rest. The first letter begins during the slow end of the drag.

Run `python pipeline/localize14/ios/tests/check_quick_replies.py outputs/Directed-iOS/quick_replies.mp4` with the matching report beside the video. The check tracks a row of text throughout the drag and the left edge of the glass input around both taps. It assumes the English light theme and this chat's green wallpaper. Add `--reference /path/to/quick_replies.mp4` to compare row positions at the same frames in the 60 fps source.

### Premium profile badge

Run `./render.sh --ios profile_badge --check` and then `./render.sh --ios profile_badge` on the same simulator. The [five-second timeline](direction/profile_badge.json) keeps the catalog's two gestures. It arms each flight before the corresponding navigation tap. Keep the sticker on its 180-frame cycle when adjusting the return.

The tap indicators are timed to frames 23 and 143. The chat needs time to load, so the client presses the row on frame 139. The optional `ringDelayFrames` cue shifts only the indicator by four frames. The report keeps the actual contact in `frame` and the indicator in `ring_frame`. The flights start on frames 27 and 149. The sticker resumes at phase 110 on frame 140, keeping the loop in phase while the chat slides back. The studio reference holds the sticker until frame 197. The judder detector checks the first moving pose for a repeated source frame and both flights for short holds. The static list is outside those windows.

`badge_flight.py` uses the studio model's centre exposure at each 60 fps tick. Each flight makes one full turn following `review9/studio/flight8.py`. The client measures both resting positions during rehearsal and reads the native icon and tint from each badge. The lighting and outline follow separate curves from `review11/badge/render.py`. The two are combined into one texture per pose during warmup. This keeps the flat icon visible until launch and restores the flat colour before the star lands.

The demo's navigation samples the same sixth-order curve as `art/icons.py` over 44 and 47 frames. The native controller determines when the slide can start. Compare its visible motion in the finished capture as well as that of the star. The original studio renderer integrates three exposures per pose. Minor differences in edges and lighting are expected in the client. The only post-production overlay in this scene is the touch indicator.

Check `badge_flights` in the output report for 59 poses to the list and 52 back to the chat. The exporter requires both rehearsed flights, cached playback and matching endpoints. For each directed flight, one Core Animation transaction hides the source and displays the first pose at rest. The last pose holds until the client removes the sprite and restores the destination in the same transaction. Crossfading two independently moving layers creates a second outline in the glass title.

Run `python pipeline/localize14/ios/tests/check_badge.py outputs/Directed-iOS/profile_badge.mp4` after export. It checks for colour jumps at rest and residual outlines at both departures and landings. It compares the moving silhouette in the MP4 against 30 studio poses per flight and reports the best timing offset in frames. The test allows two frames of variation in either direction and assumes the light iOS theme.

To compare a finished English take with the English iOS reference, run `python pipeline/localize14/ios/tests/compare_badge.py /path/to/reference.mp4 outputs/Directed-iOS/profile_badge.mp4`. Both videos are measured at 720 × 1080. The path metric samples the centre of the visible star at equal distances along each path and measures the shortest distance to the other path in both directions. The same-frame metric also reflects timing. The script estimates when the star and the chat edge cross 10%, 50% and 90% of their travel by interpolating between frames. These measurements depend on the visible silhouette, including its rotation and lighting. The colour and position filters assume the English layout.

### Disable Sharing

Run `./render.sh --ios pm_noforwards --check` and then `./render.sh --ios pm_noforwards` using the same open simulator. The [sharing script](direction/pm_noforwards.json) keeps the catalog's five gestures. The profile, menu and sheet each wait for their own control. The localized service notice uses the Last Seen text wave with a glint on its background. The album menu loses four actions in place. Leave the profile opening and the menu collapse on their native transitions. Retiming individual layers here moves the footer out of sync with the album. Telegram keeps the same chat and sticker clock running through the final zoom.

The phone demo already removes the sheet's side gutters. Give the sheet the full viewport width so both rounded top corners stay visible. The menu starts closing 98 frames after the four actions start dissolving. The 828-frame loop covers five full cycles of the dinosaur sticker.

On a staged `dismissOverlays` cue, an optional `move` track applies one duration and curve to the native menu shrink, fade, background and album return. The stage window controls which animations are picked up. The motion profile scales the track once. Here the transition lasts 33 frames, followed by 9 frames before the screenshot flash. Without a track the usual per-layer timing applies.

The two `move` tracks on `hideMessages` and `showMessages` control the screenshot preview. Keep `resetNoForwards` one tick before `showMessages`. Turning sharing back on earlier can restore history opacity during the hold. The client uses Telegram's localized screenshot title and icon. The visible keyboard strip in the illustration comes from the original `pm-keyboard.png`. Its opaque corners contain a different wallpaper. The client masks them to the keyboard's rounded outline so the live wallpaper continues behind the keyboard during the zoom. There is no typing in this scene.

Check `blocked_screenshot` in the output report. Warm-up and capture both verify that the menu collapsed in place and the history stayed hidden during the reset. The exporter checks the title area and looks for message edges or sticker colors on the pink wallpaper throughout the hold. These visual checks depend on this scene's palette and layout. Review the actual text and the entry and exit in the MP4.

Run `python pipeline/localize14/ios/tests/check_sharing.py outputs/Directed-iOS/pm_noforwards.mp4` with the matching JSON report beside the English MP4. It measures the visible depth of both sheet corners, checks for a color seam next to the keyboard and tracks the shrinking menu against the photo album. Only moving frames count towards the dismissal check.

### Individual catalog takes

Use the simulator setup above with a client built from this checkout. `--scene` takes the localized catalog key, including any take suffix. It defaults to `more_upload` for compatibility. From the repository root, run

```sh
P=pipeline/localize14/ios
python "$P/continuous.py" --scene more_upload --lang en --device 1 \
    --capture-codec hevc --motion "$P/timelines/more_upload.motion.json" --output outputs/Timeline/more_upload.mp4
```

The catalog supplies the base duration, crop, actions and warm-up policy. The client runs one timeline for the entire recording. When warm-up is enabled it runs separately before capture. Warm-up-only actions and recording-only actions have separate dependency graphs. The normal batch entry point and Android pipeline are unchanged.

The optional `--capture-codec` selects H.264 (default) or HEVC for the raw simulator recording. Output remains H.264. Compare `repeated_source_slots` in the reports for the same action before choosing a codec. Gaps in the client display clock are measured separately in `stalls`.

The compiled `timeline.json`, `motion.json`, source video and client logs live in `<workspace>/raw/<language>/<scene>/`. The workspace defaults to `.local/locale14/ios/timeline`. Use `--reuse` to re-export from that directory. The exporter selects whole pictures by presentation time, draws touch rings and scales to 720 × 1080. It verifies the H.264 stream and every output timestamp at 60 fps.

### Reviewing one take

Keep the same workspace, scene and language for both exports.

```sh
P=pipeline/localize14/ios
W=.local/locale14/ios/upload-review
python "$P/continuous.py" --scene more_upload --lang en --workspace "$W" --capture-codec hevc \
    --loop-preview --output outputs/Review/more_upload.mp4
python "$P/continuous.py" --scene more_upload --lang en --workspace "$W" --reuse \
    --no-rings --output outputs/Review/clean/more_upload.mp4
```

`--loop-preview` creates a separate `.loop.mp4` with three copies of the original encoded stream. It keeps both sides of each boundary. Scenes with `checks.loop`, `checks.loopRegions` or a requested preview get a visual check of the actual MP4. Define regions as `[x, y, width, height]` in output pixels. The report compares changed area and tracked motion at the boundary with nearby steps. `loop_visual.inspect` lists regions worth watching. These are review hints and can miss subtle changes. The export never blends or replaces the last frame.

`--no-rings` keeps the same capture and artwork. A continuous drag can supply samples from the client's motion curve, including its initial and final holds. Old captures fall back to their named easing. `contacts` reports contact frames and positions after cropping.

### A sticker catching a localized card

The [No Ads timeline](timelines/no_ads.json) keeps the duck visible in Telegram throughout the shot. [Its sticker](../../clips/no_ads/assets/ducks/duck-premium.tgs) isolates the character from the supplied `_058_PREMIUM_MSG` animation. It keeps the original character shapes, keyframes and layer hierarchy inside a new framing transform. The phone, its shadow, the static messages and the flying `sponsored 4` illustration are omitted. The separate sparkles are white and sit behind the duck.

The [compiler](sticker_flight.py) sets the sticker phase after gesture retiming. At the close tap the client lifts an image of the localized card from its own view. The list starts closing at `releaseFrame`. Both the sticker and card advance on the same display clock. Each pose contains the frame since the tap, lift weight, list travel weight, center x and y, width, height and clockwise rotation in degrees. Center and dimensions use the sticker's content rectangle as the unit. The last pose removes the card. Tune these keys once for all languages.

New captures record `sticker_flight` and leave `artwork` null. Export checks the warm-up, phase, release and finish in the client log. The [legacy artwork renderer](capture_art.py) still serves earlier takes whose scripts explicitly hid the sticker. Record a fresh take with the rebuilt client to see the new animation. Batch rendering and Android remain separate.

If translation changes the height of a post, channel calibration adjusts both scrolls and records the entire take again with the same settings. The close button and final post must both reach their reference rows. Uncalibrated recordings stay in the archive and cannot win. Calibration and judder share one attempt limit in continuous mode.

### Detecting judder and selecting a take

The continuous exporter checks the encoded 60 fps MP4 on every pass. A likely visible discontinuity triggers another complete recording with the same scenario, language, motion settings, capture codec and warm-up policy. The default is three **additional** attempts, four recordings in total. Set `--retakes 0` for one recording. `--reuse` always analyzes the existing take without launching the client.

The [motion check](judder.py) follows local groups of corners through two moving steps before and after a discontinuity. It looks for a sudden extra displacement or a short freeze of up to four frames with a compensating jump. It checks direction, nearby speed and acceleration so that a normal ease or reading pause can pass. Only the small areas covered by touch indicators use samples from immediately before the rings were drawn. The check never writes to the video.

- `judder.events` reports the jump frame (zero-based), time, affected range and a representative rectangle in input pixels `[x,y,width,height]`. Displacements are normalized to 720 × 1080. Each event includes nearby clock evidence when available.
- `judder.status` is `clear`, `review` for weaker evidence or no measurable motion, or `retry` for a likely discontinuity. Clock gaps alone never trigger retakes. Four equally spaced freezes confined to the same small area can indicate an embedded animation. Without matching clock evidence these stay visible for review with `cadence_frames`. The first pass without a retry request stops recording.
- `selection` identifies the winner and every attempt. Lower counts of likely discontinuities win, followed by lower total excess displacement, fewer suspicious events and fewer loop warnings. Ties keep the earlier pass. Remaining warnings set `selection.needs_review`. A failed capture cannot replace a completed take.
- Each run lives in `<workspace>/takes/<language>/<scene>/run-*/`. See `selection.json` and the numbered folders with the prepared script, raw recording, logs, MP4 and report. The chosen MP4 is copied byte for byte. The winning raw files also populate the normal workspace for `--reuse`.

For a standalone check, run `python "$P/judder.py" path/to/movie.mp4` with `P=pipeline/localize14/ios`. This sees the rendered rings and has no access to the client or capture clocks. A clear result only covers measurable motion. Very short gestures, low contrast, occlusion and long stops can escape detection. A lower frame rate inside a sticker or video can also look like a local freeze.

### Reading the clock report

The off-screen stripe is magenta at frame zero and cyan one tick later. The [capture clock](capture_clock.py) accounts for that phase and pairs decoded images with integer presentation timestamps. It preserves equal-time updates in decode order. When two separate updates land in one interval followed by an empty interval, both pictures can be retained. No frame interpolation is applied.

The adjacent JSON keeps these measurements separate.

| Field | Meaning |
| --- | --- |
| `stalls` | Gaps over 25 ms in the client's display callbacks |
| `clock.capture_gaps` | Gaps over 25 ms between consecutive updates in the raw capture, including static holds |
| `clock.source_pts`, `clock.time_base`, `clock.offset_ms` | Selected source timestamps, their unit and deviation from the 60 Hz grid |
| `clock.long_intervals` | More than 25 ms between selected pictures, even when intermediate updates exist |
| `clock.reordered_at`, `clock.retained_updates` | Reordered source indices and output indices where a separate update was kept |
| `clock.recovered_bursts` | Output intervals filled with real updates from the same take. A late update on a tap can fill that slot alone if it arrived within 0.8 frames and the following slot has a later image. |
| `repeated_source_slots` | Output frames that reused the previous source index |

A unique source index does not guarantee a distinct visual frame. None of these measurements alone estimates perceptual judder.

### Adding a scenario

Without an override the compiler keeps the localized catalog times as anchors. For a catalog confirmation immediately following a send gesture it waits for the enqueue receipt, using the original confirmation time as the earliest possible start. Other send patterns need explicit cues. A scene without messages needs no message checks.

For custom dependencies, add `timelines/<scene>.json` with a `cues` array matching the localized actions in catalog order. Use the same subdirectory for a take suffix. Give each cue a unique `id` and use `match` to assert the command, effect or action name. Use exactly one scheduling rule per cue. Times are seconds.

- `at` anchors an action to clip time. Negative times run before frame zero.
- `after` counts from the previous action's actual start plus its declared duration, including a gesture hold, zoom phases or scroll.
- `overlap` counts from another action's actual start.
- `when` waits for an incoming reply, a `glassIn` opening, the enqueue receipt of a gesture marked `sends`, confirmation of the resulting messages or completion of `deleteSent`.

Add `delay` for breathing room, `earliest` for a minimum start time and `latest` for a deadline. An unresolved dependency fails the pass at its deadline. `settled` names a gesture whose localized target must be within 0.75 pt of its destination for 30 ms before the delay begins. This checks presentation geometry. A moving target crossing that position for a single frame cannot release the cue.

A minimal explicit send sequence looks like this.

```json
{
  "cues": [
    {"id":"submit", "match":"tap", "at":1.2, "sends":true},
    {"id":"ack", "match":"confirmSentMessages", "when":"submit", "latest":2.0},
    {"id":"remove", "match":"deleteSent", "when":"ack", "delay":1.0},
    {"id":"finish", "match":"end", "when":"remove"}
  ]
}
```

The native gesture produces the message. The offline client records the local IDs returned by that enqueue and confirms only those IDs. Each confirmation binds to one gesture, even if it sent several items. Set `messageCount` on the sending gesture to require a specific number. A subsequent `deleteSent` removes the pass's confirmed messages in the current chat. A full chat reset also clears arrivals created by the pass. Stored history and unrelated pending messages stay in place. Warm-up receipts cannot release recording cues.

[The upload example](timelines/more_upload.json) opts into additional checks for restored geometry, draft text, file selection and the absence of the future attachment in the initial history. Its `native` lists declare which picker transitions each tap can control. These checks do not apply to other scenes unless declared. Preparing a catalog entry validates its data. Each scene still needs a visual review of its live capture.

### Opening the attachment picker

On a `composer.attach` tap, use `"native":["glassIn"]` to open the picker from the actual paperclip with Telegram's glass transition. In the next cue, `when` names the opening tap and `settled` names the gesture whose localized button must be stable. For example, inside a longer timeline use

```json
[
  {"id":"attach", "match":"tap", "at":1.966667, "native":["glassIn"]},
  {"id":"files", "match":"tap", "when":"attach", "settled":"files", "delay":0.38, "earliest":2.95, "latest":3.15}
]
```

The client reports `opening` once the glass transition exists and `opened` after restoring the live sheet. A cancelled transition cannot release the next cue. Both warm-up and capture must produce the callbacks in order. With `"preloadTab":"file"` on the opening tap the chat also lays out its cached file list offscreen during the hold. The export checks for `preloaded` before the next settled action. Compare the `sheet`, `settled` and `stalls` arrays across runs to check where the work lands.

For the previous bottom-up transition in upload demos, keep `"native":["sheetIn"]` with an optional `sheet` track and use `after` instead of `when`. The two openings are mutually exclusive. Closing the sheet is configured separately.

### Start at the end of the chat and receive a reply

The upload scene declares `"history": {"through":4, "media":"video", "tailCount":3}`. The compiler verifies the localized history and keeps entries 0 through 4 in the initial chat. It removes the initial scroll override. Only the prepared profile for this recording changes. The shared catalog and the file picker keep their original data.

An extra cue with `"match":"deliverIncomingMessage", "replyFromHistory":5` takes the localized sender and text from entry 5. The client inserts the reply to the last initial message when the cue runs. This supports incoming text replies to that same message before the first send. Other entries beyond the initial cutoff stay out of the chat. The attachment gesture waits for the reply receipt. Its delay gives the new bubble time to settle.

Use `checkBottom` on a cue to require the newest message to be visible above the input panel. The report's `bottom` rows contain the message ID and gap in points. For a cue triggered by receipt or confirmation, the ID must match that event. Both passes are verified.

Cue `params` override the corresponding catalog parameters. A row such as `{"match":"scroll","omit":true}` consumes the matching catalog action without scheduling it. This keeps the original catalog intact when the native list already handles the return.

In the upload scene, `deleteSent` uses `includeIncoming` and `dust` together. The client registers both visible bubbles for Telegram's deletion animation and removes their IDs in one transaction. The native chat list closes the gap. The next draft starts returning after deletion begins. The scene's `dustSpeed` sets the demo client's particle clock for this loop. With `dust` enabled, verification requires one start and one finish for the exact set of removed IDs in each pass. The layer must finish by the end of the clip. See `dust` in the export report.

The file picker covers the video during `restartDownload`. Its `loopFrom` parameter references the original download cue. The client seeks to elapsed time since that cue minus the clip duration. This accounts for a late picker transition and keeps the seek hidden.

An attachment with `prepareCaptionAt` uses the named cue once the file row settles. While the picker covers the chat, the client retains the attributed draft for the current peer and clears the input. This lets the panel shrink before Telegram measures the destination of the file animation. Only the matching native send can consume this caption. The export checks that both passes handed the caption to the selected file.

### Adjust movement without rebuilding

Install the simulator client once after updating its Swift sources. Capture both variants with the same client. Each command follows the scene's warm-up policy and records the entire scene, including the return. Separate workspaces keep the raw captures available for comparison.

```sh
P=pipeline/localize14/ios
I=.local/locale14/ios
python "$P/continuous.py" --scene no_ads --lang en --device 1 --workspace "$I/motion-default" \
    --output outputs/Motion/default/no_ads.mp4
python "$P/continuous.py" --scene no_ads --lang en --device 1 --workspace "$I/motion-tuned" \
    --motion-profile expressive --output outputs/Motion/tuned/no_ads.mp4
```

[Shared profiles](motion_profiles.json) apply to the continuous iOS path. Select one with `--motion-profile expressive` or set `"motionProfile":"expressive"` in the scene timeline. The CLI takes precedence. [The upload timeline](timelines/more_upload.json) opts in. Other scenes keep their existing behavior by default.

| Role | Default tracks | Time to peak speed | Deceleration |
| --- | --- | ---: | ---: |
| `large` | Scroll, swipe, drag, sheet entrance, flight axes | 34% | 66% |
| `text` | Badge and size zoom, caption reveal | 26% | 74% |
| `accent` | Tab dip and return | 20% | 80% |

These are asymmetric variants of `easeInOutQuint`. For normalized time `t` and peak time `p`, use `p * (t/p)^5` up to the peak and `1 - (1-p) * ((1-t)/(1-p))^5` afterwards. The two velocities agree at the join and are zero at the endpoints. With `p = 0.5` this gives the symmetric curve.

Full-height dismissals have a dedicated override. A `sheet` track on a `sheetOut` cue uses the shared `sheetExit` Bézier to spread the travel over more frames while keeping the same duration. The flight and caption tracks stay independent. Profiles without this override inherit the standard `sheet` role.

For a Stories turn between two live screens, set `params.storyTurn` to `next` or `previous` on an `open` cue. Both faces and their shading follow one track from [the motion profile](motion_profiles.json). The default lasts 0.48 × 1.25 seconds, or 36 frames at 60 fps. A scene can adjust one turn with `"motion": {"preview": {"move": {"duration": 0.52}}}` and keep the shared curve. A curve-only override keeps the base duration. Use `after` with `settled` to wait for the destination to finish moving. Check `direction.story_turns` in the capture report for actual start times, durations and occlusion.

[Message Privacy](direction/message_privacy.json) uses four turns and two paid sends. Set `params.paymentStars` on the tap targeting `composer.send` and mark the action that actually sends the message with `sends`. For the first payment that action is the confirmation tap. The client starts the five Stars on enqueue and plays Telegram's reaction effect at the avatar. Allow the flight and burst to finish before leaving the chat. The recorder checks both against `direction.payment_stars`.

[Who can message me](direction/message_privacy_legacy.json) flips the entire display, including the system clock. Use `"params": {"screenFlip": "left", "animated": false}` on an `open` cue and `"right"` for the return. The scene's `screenFlip` object specifies an even frame count and `easeInOutQuad` for the rotation angle. Schedule the navigation at the edge of the turn. The exporter detects the actual screen change near that cue, then rotates each frame from that recording around the vertical centre line. A single perspective projection couples horizontal travel and camera distance to the angle. Both edges stay centred vertically, with the largest pullback at the edge-on frame. Keep taps clear of the turn. A 48-frame flip uses 24 frames on either side of the switch. Check `artwork.turns` for the first frame, actual switch and exclusive end.

In a profiled scene, [cue overrides](timelines/more_upload.motion.json) supply base times. `--motion path.json` replaces that file. A track such as `{"duration":0.32}` inherits its role and lasts 0.4 seconds under the 1.25 multiplier. Use `{"duration":0.32,"role":"accent"}` for another role, or specify an explicit `quint`, `bezier` or `spring` instead. Explicit curves keep their shape parameters. The compiler scales track durations once. Tap holds, reading holds, delays, sticker rates, and video playback use their own clocks. The native glass opening and deletion particles retain Telegram's curves with scaled durations.

For catalog scenes, visible scroll, drag and swipe tracks inherit the base gesture duration. The compiler stretches those intervals, moves later anchors by the accumulated difference, and rounds the clip boundary up to a whole frame. Actions within a gesture retain their relative phase. Overlapping movements need an authored timeline. Before-frame-zero preparation is left alone. For authored graphs use `after`, `when` and `settled`, then set the loop boundary with `frames` and check deadlines. The upload example runs for 438 frames with two full sticker cycles. Review each newly enabled scene for embedded media, native interactions, and loop timing.

Changing the profile requires a fresh capture. For another export from the same raw video, use `--reuse` with its `--workspace` and omit `--motion` and `--motion-profile`. The saved `motion.json` contains resolved durations and curves. The output JSON includes the captured profile, cue times and client events. A missing transition or sticker clock fails verification.

A track specifies a duration in seconds and one easing function. For example, `{"duration": 0.5, "bezier": [0.26, 0, 0.16, 1]}` is a cubic Bézier with two control points. Both x coordinates must lie between 0 and 1. For a spring, replace `bezier` with `"spring": {"mass": 1, "stiffness": 260, "damping": 23, "velocity": 0}`. Initial velocity is optional and measured in units of travel per second. Springs ease out any remaining displacement in the final quarter of the track.

| Cue | Controls |
| --- | --- |
| `badge`, `size` | `zoomIn` and `zoomOut` tracks, peak `scale` and seconds to `hold`. The next dependent cue waits for all three phases. |
| `attach`, `send` | A `sheet` track is available for `sheetIn` and `sheetOut`. With `glassIn`, Telegram owns the opening curve. |
| `files` | `bounce` with `distance` in points and separate `down` and `up` tracks. Optional `rebound` adds a counter-movement as a fraction of the distance. |
| `send` | `flight.x` and `flight.y` start together. The shorter axis stops while the longer one finishes. Optional `flight.reveal` opens the caption mask within that flight. |
| All three taps | `hold` in seconds from finger down to finger up. |
| `stickers` | `stickers` maps emoji to a `phase` in [0, 1) at exported frame zero and a `rate` in source frames per 60 Hz tick. Use `*` as a fallback. |

Direct client scripts can also set `motion.move`, `motion.settle` and `motion.release` for a drag or swipe. The latter two are seconds before and after the movement. For scenes using a return scroll, `logGeometry` with `rememberPosition` records the initial bubble positions. A scroll with `toMessage`, `topAtStart` and `track` follows the message back to its measured position as the input grows. Check display gaps, video playback and message stability separately from the frame rate.

Run the scheduler and export checks locally with

```sh
P=pipeline/localize14/ios
python -m unittest discover -s "$P/tests"
xcrun swiftc clients/ios/submodules/TelegramUI/Sources/OfflineDemoTimeline.swift \
    "$P/tests/TimelineTests.swift" -o .local/timeline-tests
.local/timeline-tests
```

After preparing the localization assets, run every localized story through the scheduler with simulated native callbacks. The first command checks the directed timelines. The other two exercise the individual catalog takes with their base settings and with the shared profile. These checks assume settled UI targets and verify cue delivery without launching a device or rendering videos.

```sh
python pipeline/localize14/ios/tests/check_scenarios.py --lang all --directed
python pipeline/localize14/ios/tests/check_scenarios.py --lang all
python pipeline/localize14/ios/tests/check_scenarios.py --lang all --motion-profile expressive
```

Check the file landing in a continuous export with its adjacent timing JSON. Profiled upload captures also track the first document icon against its neighbor while the picker dismisses. An empty row fails the check. For scenes with bottom checks this also compares the last three frames against the first in the 32-pixel strip below the input. A mean luma change above two levels flags a possible bubble remaining at the loop boundary. This image check assumes the upload fixture, its stationary wallpaper, and 720-pixel export width.

```sh
python pipeline/localize14/ios/tests/check_upload_landing.py outputs/Timeline/more_upload.mp4
```

Before the reply, the profiled upload check compares the height of both text lines to the white stop square in every frame. This catches a stale text bitmap during zoom even when the file size changes. The detector assumes the incoming video has a left-aligned two-line badge at 1× to 1.9× zoom.

The check tracks the green document icon from 300 ms after the send tap until deletion, return scrolling or draft restoration begins, whichever comes first. A vertical step over two pixels fails the check.
