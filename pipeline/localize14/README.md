# Capture and review

Run `./render.sh` from the [repository root](../../README.md) for all 1,280 clips. The [scene catalog](bootstrap/scenes.json) defines timing, framing and processing for both platforms. Each selected scene includes its English reference.

## Target a scene

Use the project virtual environment from the checkout root. With both prepared devices running, try one translation.

```sh
P=pipeline/localize14
python "$P/rebuild.py" run --scene no_ads --lang de --decode
```

Add `--platform ios` or `--platform android` to limit the run. The pipeline reuses verified shots. See [iOS](ios/README.md), [Android](android/README.md), [translations](ui/README.md) and [finishing](polish/README.md) for targeted changes.

## Review flagged frames

1. Open `.local/output/Review-17/index.html` and compare the localized clip with English. `changes.html` in the same folder links each note from the previous review to its frames. Set `PREMIUM_PROJECT` before running to change the output root. The player starts at frame 1 and the reports start at 0.
2. Check `.local/locale14/r17/report.json` for withheld clips and `.local/locale14/r17/review/summary.json` for errors and motion flags.
3. Run `python "$P/inspect_motion.py" ru/iOS/quick_replies` with the flagged key. Inspect both files at the reported frames. Correct actual issues and repeat the affected capture or finishing pass.
4. Only for a confirmed false alarm, repeat that command with `--confirmed CLIP_SHA256 EN_SHA256 --reason "…"`. Use the two printed hashes and describe the interval and finding in at least 28 characters. A changed clip needs a fresh review.
5. Run `python "$P/rebuild.py" check --decode`. Add `--partial` for work in progress. Only the complete set produces `verification.json` for [grouped delivery](group_delivery.py).
