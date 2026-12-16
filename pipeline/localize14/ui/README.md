# Demo translations

Run `./render.sh` from the [repository root](../../../README.md) for the full set. Edit the sources below before generating new takes.

- [Telegram language packs](../../assets/language-packs/) and [exports](exports/) supply interface text. [packs.py](packs.py) applies overrides and [post.py](post.py) builds captions.
- [English scenes](../../clips/) and [localized profiles](../../l10n/) supply conversations. Add dialogue changes in `more/<language>.json`.
- The `cast_*` tables, [casting.py](casting.py) and [personas.py](personas.py) keep local names consistent across messages, profiles and taps.
- [ai_labels.py](ai_labels.py) defines compact names for the six AI styles.

## Check local changes

From a prepared checkout with the project virtual environment active, run

```sh
P=pipeline/localize14
python "$P/ui/bootstrap.py"
python "$P/ui/bootstrap.py" --check
python "$P/ios/rebuild.py" bootstrap
python "$P/ui/check_matrix.py"
```

The dictionary check rebuilds the packs in a temporary directory and compares them byte for byte. The matrix check compares both platforms with English without booting a device. Review missing strings, names, style order, external paths and timing differences before recording. For exported clips, follow the [review guide](../README.md).
