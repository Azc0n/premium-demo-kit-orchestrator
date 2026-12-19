# Telegram Premium demos

Render 32 demos in 20 languages for iOS and Android (1,280 MP4s at 60 fps).

**Requires** an Apple silicon Mac, Python 3.9, [Xcode and Metal](pipeline/localize14/ios/README.md), [JDK 17 and Android SDK tools](pipeline/localize14/android/README.md), FFmpeg with x264 and several hundred GB free.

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

Use `./render.sh --ios effects --lang all` for the same feature in all
catalog languages. The movies go to `outputs/Localized-iOS/effects/`.
The sibling `effects.reports/` directory holds one JSON report per movie.

Directed iOS recordings run in sequence on one simulator, including
retakes. A second recording command waits for the current batch. The
recorder prefers an already running project simulator and leaves it open.
To pin a slot, use `./render.sh --ios effects --lang all --device 2`.
Use `./render.sh --ios all` for the English set in `outputs/Directed-iOS/all/`.

## Full two-platform batch

```sh
./render.sh
```

[Review](pipeline/localize14/README.md) at `.local/output/Review-17/index.html`. Verified exports go to `.local/output/Final-17/`.
