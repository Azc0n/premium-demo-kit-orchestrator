# Android capture (legacy Review 5)

For current exports, run [`./render.sh`](../../README.md) at the repository root.

These 32 English scenarios use a disposable `pixel-paywall` AVD with `adb root`, `timeout` on PATH and an offline Gradle cache. Prepare the [Android client](../../clients/android/README.md) first. From the repository root, use a fresh workspace and a free even port from 5554 to 5584.

```sh
.venv/bin/python tools/prepare.py
cd .local/project/pipeline/review5-android
REBUILD=1 PORT=5582 bash replay.sh rich_formatting
PORT=5582 bash replay.sh effects todo
SCALE=7 PORT=5584 bash replay.sh faster_download
```

Each run starts and stops a read-only emulator. `REBUILD=1` forces a new build. `SCALE` slows capture. Effects temporarily resizes the screen, and Todo and Wallpapers import photos.

Under `bench/<batch>/`, find raw video and timing data in `clips/<feature>/out`, previews in `mp4` and checks in `logs`. Check the zero-based [finishing hooks](post/hooks.json) against the new timing before applying tap overlays. See [profile hashes](audit/profiles.json), [preview checks](audit/verified.json), [exports](audit/exports) and the [frame audit](../review5-ios/audit/frames/README.md).
