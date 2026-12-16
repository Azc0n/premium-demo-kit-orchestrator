#!/bin/zsh
# Screen recording of a simulator / Android device for a promo clip.
#
#   record.sh start <out.mp4> [udid|serial]   # starts recording in the background (DEMO_DISPLAY picks a panel)
#   record.sh stop                            # stops it (SIGINT for simctl, Ctrl-C equivalent for adb)
#
# iOS: `xcrun simctl io <udid> recordVideo` (native resolution, variable frame rate — the compositor
# resamples to 60 fps). Android: `adb exec-out screenrecord` is limited to 3 minutes; scrcpy with
# --record gives better quality. Set PLATFORM=android for the adb path.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
STATE="${TMPDIR:-/tmp}/promo-demo-record"
mkdir -p "$STATE"
case "$1" in
  start)
    OUT="$2"; DEV="${3:-${DEMO_UDID:-booted}}"
    if [ "${PLATFORM:-ios}" = "android" ]; then
      adb -s "$DEV" exec-out screenrecord --bit-rate 16000000 --output-format=h264 - > "$STATE/raw.h264" 2> "$STATE/log" &
      echo $! > "$STATE/pid"; echo "$OUT" > "$STATE/out"
    else
      # DEMO_DISPLAY: a display port UUID from `simctl io <udid> enumerate` for devices with several panels
      # (iPhone Duo: width 1398 = outer, 2007 = inner); the default is the device's primary display.
      xcrun simctl io "$DEV" recordVideo --codec h264 --force ${DEMO_DISPLAY:+--display="$DEMO_DISPLAY"} "$OUT" > "$STATE/log" 2>&1 &
      echo $! > "$STATE/pid"; echo "$OUT" > "$STATE/out"
    fi
    sleep 1.5
    echo "recording → $OUT (pid $(cat "$STATE/pid"))" ;;
  stop)
    kill -INT "$(cat "$STATE/pid")" 2>/dev/null || true
    sleep 3
    if [ "${PLATFORM:-ios}" = "android" ]; then
      "$HERE/node_modules/ffmpeg-static/ffmpeg" -y -loglevel error -r 60 -i "$STATE/raw.h264" -c copy "$(cat "$STATE/out")"
    elif [ -f "$STATE/out" ] && [ "${KEEP_VFR:-0}" != 1 ]; then
      # simctl records at a variable frame rate (~80 fps on an M-series Mac); the take is re-timed to a constant
      # 60 fps so it can be used as is. The raw recording stays next to it as <name>-raw.mp4.
      OUT="$(cat "$STATE/out")"; RAW="${OUT%.mp4}-raw.mp4"; mv "$OUT" "$RAW"
      "$HERE/node_modules/ffmpeg-static/ffmpeg" -y -loglevel error -i "$RAW" -vf fps=60 -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -movflags +faststart "$OUT"
      echo "60 fps take → $OUT (raw: $RAW)"
    fi
    tail -2 "$STATE/log" ;;
  *) echo "usage: record.sh start <out.mp4> [udid] | stop"; exit 1 ;;
esac
