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
    --motion "$P/timelines/more_upload.motion.json" --output outputs/Timeline/more_upload.mp4
```

The catalog supplies the duration, crop, actions and warm-up policy. The client runs one timeline for the entire recording. When warm-up is enabled it runs separately before capture. Warm-up-only actions and recording-only actions have separate dependency graphs. The normal batch entry point and Android pipeline are unchanged.

The compiled `timeline.json`, `motion.json`, source video and client logs live in `<workspace>/raw/<language>/<scene>/`. The workspace defaults to `.local/locale14/ios/timeline`. Use `--reuse` to re-export from that directory. The exporter reads the saved settings and selects whole frames by timestamp relative to the sync stripe outside the selected crop. It draws touch rings and scales to 720 × 1080 at 60 fps. The adjacent JSON lists cue timings, native message events, display gaps over 25 ms and repeated source indices. A unique source index does not guarantee a distinct visual frame.

### Adding a scenario

Without an override the compiler keeps the localized catalog times as anchors. For a catalog confirmation immediately following a send gesture it waits for the enqueue receipt, using the original confirmation time as the earliest possible start. Other send patterns need explicit cues. A scene without messages needs no message checks.

For custom dependencies, add `timelines/<scene>.json` with a `cues` array matching the localized actions in catalog order. Use the same subdirectory for a take suffix. Give each cue a unique `id` and use `match` to assert the command, effect or action name. Use exactly one scheduling rule per cue. Times are seconds.

- `at` anchors an action to clip time. Negative times run before frame zero.
- `after` counts from the previous action's actual start plus its declared duration, including a gesture hold, zoom phases or scroll.
- `overlap` counts from another action's actual start.
- `when` waits for the referenced native operation to finish. Supported events are the enqueue receipt of a gesture marked `sends`, confirmation of the resulting messages and completion of `deleteSent`.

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
| `attach`, `send` | `sheet` track for opening or closing the attachment picker. |
| `files` | `bounce` with `distance` in points and separate `down` and `up` tracks for the tab switch. |
| `send` | `flight.x` and `flight.y` tracks start together. The shorter axis stops while the longer one finishes. The sheet can move concurrently. |
| All three taps | `hold` in seconds from finger down to finger up. |
| `return` | A single `move` track overrides the sampled scroll curve, keeping the localized action and total travel. |
| `stickers` | `stickers` maps emoji to a `phase` in [0, 1) at exported frame zero and a `rate` in source frames per 60 Hz tick. Use `*` as a fallback. |

Direct client scripts can also set `motion.move`, `motion.settle` and `motion.release` for a drag or swipe. The latter two are seconds before and after the movement. This scene uses taps and a programmatic return scroll. Keep the last movement within the timeline's cleanup deadline. Check display gaps, video playback and message stability separately from the frame rate.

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

Check the file landing in a continuous export with its adjacent timing JSON.

```sh
python pipeline/localize14/ios/tests/check_upload_landing.py outputs/Timeline/more_upload.mp4
```

This tracks the green document icon from 300 ms after the send tap until the draft starts returning. A vertical step over two pixels fails the check. The initial flight, horizontal easing and deliberate return scroll are outside this metric.
