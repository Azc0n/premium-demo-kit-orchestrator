#!/usr/bin/env bash
# Runtime check of theme recoloring on the page currently open in the app (debug builds only).
#
# For each direction: switch the theme in place (instant) and screenshot ("recolored"), then recreate all fragment views in
# the new theme and screenshot again ("fresh"). Pixels that differ are spots that did not recolor (or were not recolored the
# same way a fresh page draws them). Sheets / dialogs / popups are not recreated by the rebuild: close them, or treat their
# diffs as reference-less.
#
# usage: Tools/theme_verify.sh [-s serial] [-p package] [-o outdir] [--once] [--threshold N] [--crop-top PX]
#   outdir/<n>_recolored.png, <n>_fresh.png, <n>_diff.png (white = mismatch), and a summary line per direction
set -euo pipefail
ADB=(adb); PKG=org.telegram.messenger.beta; OUT=theme_verify_out; ONCE=0; THR=24; CROP_TOP=120
while [ $# -gt 0 ]; do
    case "$1" in
        -s) ADB=(adb -s "$2"); SERIAL_ARGS=(-s "$2"); shift 2 ;;
        -p) PKG="$2"; shift 2 ;;
        -o) OUT="$2"; shift 2 ;;
        --once) ONCE=1; shift ;;
        --threshold) THR="$2"; shift 2 ;;
        --crop-top) CROP_TOP="$2"; shift 2 ;;
        *) echo "unknown argument: $1" >&2; exit 1 ;;
    esac
done
DIR="$(cd "$(dirname "$0")" && pwd)"
TOGGLE=("$DIR/theme_toggle.sh" ${SERIAL_ARGS[@]+"${SERIAL_ARGS[@]}"} -p "$PKG")
mkdir -p "$OUT"
shot() { "${ADB[@]}" exec-out screencap -p > "$1"; }
compare() {  # $1 recolored $2 fresh $3 diff -> prints mismatch percentage
    ffmpeg -loglevel error -y -i "$1" -i "$2" -filter_complex \
        "[0]crop=iw:ih-$CROP_TOP:0:$CROP_TOP[a];[1]crop=iw:ih-$CROP_TOP:0:$CROP_TOP[b];[a][b]blend=all_mode=difference,format=gray,geq=lum='if(gt(lum(X\,Y)\,$THR)\,255\,0)'" \
        -frames:v 1 "$3"
    ffmpeg -hide_banner -i "$3" -vf signalstats,metadata=print:key=lavfi.signalstats.YAVG -f null - 2>&1 \
        | sed -n 's/.*YAVG=\([0-9.]*\).*/\1/p' | head -1 | awk '{ printf "%.3f", $1 / 255 * 100 }'
}
N=1
for dir in 1 2; do
    "${TOGGLE[@]}" toggle instant > /dev/null; sleep 2
    shot "$OUT/${N}_recolored.png"
    "${TOGGLE[@]}" rebuild > /dev/null; sleep 2.5
    shot "$OUT/${N}_fresh.png"
    PCT="$(compare "$OUT/${N}_recolored.png" "$OUT/${N}_fresh.png" "$OUT/${N}_diff.png")"
    echo "direction $N: ${PCT}% of pixels differ (threshold $THR) -> $OUT/${N}_diff.png"
    N=$((N + 1))
    [ "$ONCE" = 1 ] && break
done
