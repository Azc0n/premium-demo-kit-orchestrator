# Telegram Premium demos

Use `./render.sh --ios` for the continuous iOS workflow. Each of the 32
features has a timeline. The recorder runs one story per take, exports
720 × 1080 at 60 fps and selects a complete recording after motion checks.
The [original two-platform batch](#full-two-platform-batch) covers 32 demos
in 20 languages for iOS and Android (1,280 MP4s).

[Руководство по этапам 0–7 и статус всех 32 сцен](docs/IOS_ORCHESTRATOR.md) ·
[iOS authoring reference](pipeline/localize14/ios/README.md#authoring-one-feature) ·
[Motion reports](pipeline/localize14/ios/README.md#detecting-judder-and-selecting-a-take)

**iOS requirements** — Apple silicon, Python 3.9, [Xcode, Metal and the simulator runtime](pipeline/localize14/ios/README.md), FFmpeg with x264. For the full batch also install [JDK 17 and Android SDK tools](pipeline/localize14/android/README.md) and allow several hundred GB of free space.

Clone into a path without spaces. Run from the repository root.

## One directed iOS demo

On an [iOS capture Mac](pipeline/localize14/ios/README.md), run the English
message effects scene from its checked-in choreography.

```sh
./render.sh --ios effects --check
./render.sh --ios effects
```

The second command builds the simulator app, runs the warm-up and records
the feature. It saves the selected complete take and its JSON report in
`outputs/Directed-iOS/`. See [how to direct another feature](pipeline/localize14/ios/README.md#authoring-one-feature).

Review English first. Run `./render.sh --ios effects --lang all --check`,
then `./render.sh --ios effects --lang all` for the same feature in all
20 languages, including a fresh English take. The movies go to `outputs/Localized-iOS/effects/`.
The sibling `effects.reports/` directory holds one JSON report per movie.

Directed iOS recordings run in sequence on one simulator, including
retakes. A second recording command waits for the current batch. The
recorder prefers an already running project simulator and leaves it open.
To pin a slot, use `./render.sh --ios effects --lang all --device 2`.
Use `./render.sh --ios all` for the English set in `outputs/Directed-iOS/all/`.

## What runs in a directed take

| Stage | Responsibility | Entry point |
| --- | --- | --- |
| 0 | Verify assets and prepare localized offline scenes | [Preparation](pipeline/localize14/ios/rebuild.py) |
| 1 | Sequence gestures, client events and reading holds on one clock | [Scheduler](clients/ios/submodules/TelegramUI/Sources/OfflineDemoTimeline.swift) |
| 2 | Drive gestures and animation from the demo client | [Client runner](clients/ios/submodules/TelegramUI/Sources/OfflineDemoScriptRunner.swift) |
| 3 | Await message delivery, confirm sends and reset the chat | [Scenario compiler](pipeline/localize14/ios/scenario.py) |
| 4 | Coordinate attachment glass, tab feedback and file insertion | [4 GB example](pipeline/localize14/ios/timelines/more_upload.json) |
| 5 | Share motion curves and typing, tune individual cues | [Motion profiles](pipeline/localize14/ios/motion_profiles.json) |
| 6 | Sample a single recording by presentation time and check the loop | [Capture clock](pipeline/localize14/ios/capture_clock.py) |
| 7 | Detect jumps and holds, retry up to three times and select one take | [Detector](pipeline/localize14/ios/judder.py) · [Recorder](pipeline/localize14/ios/continuous.py) |

These are parts of the same workflow. A scene uses the interactions it needs.
`--check` simulates client callbacks without recording. For a live run check
`selection.needs_review`, the motion report and the loop in the MP4.

## Full two-platform batch

```sh
./render.sh
```

[Review](pipeline/localize14/README.md) at `.local/output/Review-17/index.html`. Verified exports go to `.local/output/Final-17/`.
