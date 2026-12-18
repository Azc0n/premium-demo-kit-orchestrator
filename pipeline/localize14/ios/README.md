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

## Continuous more_upload pilot

Use the simulator setup above with a client built from this checkout. From the repository root, run

```sh
P=pipeline/localize14/ios
python "$P/continuous.py" --lang en --device 1 --output outputs/Timeline/more_upload.mp4
```

The command runs a full warm-up, resets the chat and records one take. Add `--reuse` to re-export the last continuous take for the same language. Raw files and localized scripts live under `.local/locale14/ios/timeline/`. Conventional batch renders still use the original catalog and finishing path.

Edit [the timing file](timelines/more_upload.json) to adjust the scene. The script keeps the localized actions, attachment and caption. Each row matches the corresponding catalog action and replaces its absolute time with a cue. Times are seconds.

- `at` anchors an action to clip time. Negative times run before frame zero.
- `after` counts from the previous action's actual start plus its declared duration. For this pilot that includes tap holds, the three phases of each size effect and the scroll duration.
- `overlap` counts from another action's actual start. The return scroll starts a frame after the composer begins filling.
- `settled` names a tap whose localized target must be within 0.75 pt of its destination for 30 ms before the delay begins. This checks presentation geometry, not completion of every UIKit animation.
- `delay` adds breathing room. `earliest` preserves a minimum hold. `latest` bounds the start time so a delayed sheet cannot silently shorten the return.

The exporter selects whole frames by timestamp relative to the sync stripe. It crops the bottom of the screen, draws the recorded touch rings and scales to 720 × 1080 at 60 fps. The last frame comes from the same clock as all the others. The adjacent JSON lists timings, measured display gaps over 25 ms and repeated source indices. A unique source index does not guarantee a distinct visual frame.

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

Check the file landing in a continuous export with its adjacent timing JSON.

```sh
python pipeline/localize14/ios/tests/check_upload_landing.py outputs/Timeline/more_upload.mp4
```

This tracks the green document icon from 300 ms after the send tap until the draft starts returning. A vertical step over two pixels fails the check. The initial flight, horizontal easing and deliberate return scroll are outside this metric.
