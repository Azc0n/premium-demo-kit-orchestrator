# iOS capture (legacy Review 5)

For current exports, run [`./render.sh`](../../README.md) at the repository root.

These 35 scenarios originally ran on Telegram 13.2. Screen geometry, device state and Photos order affect replays. Use a [dedicated simulator](../../clients/ios/DEMO.md) with the demo app installed. From the repository root, prepare a fresh workspace, validate the scenarios and record a sample.

```sh
.venv/bin/python tools/prepare.py
cd .local/project/pipeline/review5-ios
python3 replay.py all --check
python3 replay.py quick_replies
```

For `wallpapers`, set `DEMO_UDID` to the booted simulator. Import the 12 photos **once** into an empty library from the same working directory. Repeating this step creates duplicates. Check that `05-eiffel.jpg` is in row 2, column 2.

```sh
for n in 12 11 10 09 08 07 06 05 04 03 02 01
do
  xcrun simctl addmedia "${DEMO_UDID:?}" ../clips/wallpapers/assets/gallery/"$n"-*.jpg || break
  sleep 1
done
```

[`takes.json`](takes.json) records paths, checksums and new takes (`newSession`). The [selection log](audit/selected.json) and [timeline markers](audit/moments.json) use zero-based indices. See the [frame audit](audit/frames/README.md) for player numbering.
