# Scene finishing

The [full run](../../../README.md) calls these passes automatically through `./render.sh`. They cover `effects`, `faster_download`, `peer_colors` and `pm_noforwards` on both platforms.

Prepare the [language packs](../ui/README.md) and capture the scene first. Masters live in `.local/locale14/<platform>/masters/<language>/<scene>.mp4`. Retain the matching `ios/raw` or `android/takes` directory with its events, tap positions and frame map.

## Preview one take

From the checkout root in the project virtual environment, run

```sh
python pipeline/localize14/polish/polish14.py --one ar android effects --test
```

The preview stays in `.local/locale14/polish`. Omit `--test` to publish the finished master. Use `--batch en` or `--batch all` to resume a batch by checksum. Missing masters fail the batch. Use `--watch` to process new takes as they arrive.

For iOS effects, keep the simulator running so the [main pipeline](../rebuild.py) can capture an extra layer if needed. After a finishing change, repeat export and [verification](../README.md).

## Check AI editor controls

Run `python pipeline/localize14/polish/check_ai.py --root .local/output/Review-16/premium` to inspect all 40 exports for misplaced style labels, tap alignment and horizontal scrollbars. Use `--partial` during export or filter with `--code ru --platform android`. Review short flashes and text changes in the player.
