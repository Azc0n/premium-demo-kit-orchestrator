# iOS Simulator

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

Use `--jobs 2` on the build step to reduce memory pressure. Keep the Bazel outputs for native reference capture. The first device setup creates a dedicated simulator and records its UUID in `.local/locale14/ios/dev/1`. Pass `--udid` to select an existing disposable simulator on first setup. Use a separate `--device` number per parallel capture.

Keep the simulator running through finishing. If the pipeline reports missed presentations, reduce system load and retry. Check `.local/locale14/ios/input-report.json` for stale inputs and follow the [review procedure](../README.md) for flagged clips.

## Continuous iOS captures

Use the simulator setup above with a client built from this checkout. `--scene` takes the localized catalog key, including any take suffix. It defaults to `more_upload` for compatibility. From the repository root, run

```sh
P=pipeline/localize14/ios
python "$P/continuous.py" --scene more_upload --lang en --device 1 \
    --capture-codec hevc --motion "$P/timelines/more_upload.motion.json" --output outputs/Timeline/more_upload.mp4
```

The catalog supplies the duration, crop, actions and warm-up policy. The client runs one timeline for the entire recording. When warm-up is enabled it runs separately before capture. Warm-up-only actions and recording-only actions have separate dependency graphs. The normal batch entry point and Android pipeline are unchanged.

The optional `--capture-codec` selects H.264 (default) or HEVC for the raw simulator recording. Output remains H.264. Compare `repeated_source_slots` in the reports for the same action before choosing a codec. Gaps in the client display clock are measured separately in `stalls`.

The compiled `timeline.json`, `motion.json`, source video and client logs live in `<workspace>/raw/<language>/<scene>/`. The workspace defaults to `.local/locale14/ios/timeline`. Use `--reuse` to re-export from that directory. The exporter reads the saved settings and selects whole frames by timestamp relative to the sync stripe outside the selected crop. It draws touch rings and scales to 720 × 1080 at 60 fps. The adjacent JSON lists cue timings, native message events, display gaps over 25 ms and repeated source indices. A unique source index does not guarantee a distinct visual frame.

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

Install the simulator client once after updating its Swift sources. Capture both variants with the same client. Each command runs its own warm-up and records the entire scene, including the return. Separate workspaces keep the raw captures available for comparison.

```sh
P=pipeline/localize14/ios
I=.local/locale14/ios
python "$P/continuous.py" --lang en --device 1 --workspace "$I/motion-default" \
    --output outputs/Motion/default/more_upload.mp4
python "$P/continuous.py" --lang en --device 1 --workspace "$I/motion-tuned" \
    --motion "$P/timelines/more_upload.motion.json" --output outputs/Motion/tuned/more_upload.mp4
```

[The example profile](timelines/more_upload.motion.json) uses the IDs from the timeline. Omit any cue or parameter to keep the catalog behavior. Changing the profile requires a fresh capture. For another export from the same raw video, use `--reuse` with its `--workspace` and omit `--motion`. The output JSON includes the captured settings, cue times and the client events for the running take. A missing transition or sticker clock fails verification.

A track specifies a duration in seconds and one easing function. For example, `{"duration": 0.5, "bezier": [0.26, 0, 0.16, 1]}` is a cubic Bézier with two control points. Both x coordinates must lie between 0 and 1. For a spring, replace `bezier` with `"spring": {"mass": 1, "stiffness": 260, "damping": 23, "velocity": 0}`. Initial velocity is optional and measured in units of travel per second. Springs ease out any remaining displacement in the final quarter of the track.

| Cue | Controls |
| --- | --- |
| `badge`, `size` | `zoomIn` and `zoomOut` tracks, peak `scale` and seconds to `hold`. The next dependent cue waits for all three phases. |
| `attach`, `send` | A `sheet` track is available for `sheetIn` and `sheetOut`. With `glassIn`, Telegram owns the opening curve. |
| `files` | `bounce` with `distance` in points and separate `down` and `up` tracks for the tab switch. |
| `send` | `flight.x` and `flight.y` tracks start together. The shorter axis stops while the longer one finishes. The sheet can move concurrently. |
| All three taps | `hold` in seconds from finger down to finger up. |
| `stickers` | `stickers` maps emoji to a `phase` in [0, 1) at exported frame zero and a `rate` in source frames per 60 Hz tick. Use `*` as a fallback. |

Direct client scripts can also set `motion.move`, `motion.settle` and `motion.release` for a drag or swipe. The latter two are seconds before and after the movement. For scenes using a return scroll, `logGeometry` with `rememberPosition` records the initial bubble positions. A scroll with `toMessage`, `topAtStart` and `track` follows the message back to its measured position as the input grows. Check display gaps, video playback and message stability separately from the frame rate.

Run the scheduler and export checks locally with

```sh
P=pipeline/localize14/ios
python -m unittest discover -s "$P/tests"
xcrun swiftc clients/ios/submodules/TelegramUI/Sources/OfflineDemoMotion.swift \
    "$P/tests/MotionTests.swift" -o .local/motion-tests
.local/motion-tests "$P/timelines/more_upload.motion.json"
xcrun swiftc clients/ios/submodules/TelegramUI/Sources/OfflineDemoTimeline.swift \
    "$P/tests/TimelineTests.swift" -o .local/timeline-tests
.local/timeline-tests
```

After preparing the localization assets, run every localized take through the Swift scheduler with simulated native callbacks. This test assumes settled UI targets and checks cue delivery. It does not launch a device or render videos.

```sh
python pipeline/localize14/ios/tests/check_scenarios.py --lang all
```

Check the file landing in a continuous export with its adjacent timing JSON. For scenes with bottom checks this also compares the last three frames against the first in the 32-pixel strip below the input. A mean luma change above two levels flags a possible bubble remaining at the loop boundary. This image check assumes the stationary upload wallpaper and 720-pixel export width.

```sh
python pipeline/localize14/ios/tests/check_upload_landing.py outputs/Timeline/more_upload.mp4
```

This tracks the green document icon from 300 ms after the send tap until deletion, return scrolling or draft restoration begins, whichever comes first. A vertical step over two pixels fails the check.
