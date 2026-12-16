#!/bin/zsh
# ios_take.sh <feature> <log> [--loop] [--normalize "<normalize_take.py options>"] [--tries N] [--allow-seam]
#             [--region top|bottom] [--dissolve N] [--frames N]
#
# One iOS delivery attempt of a clip from the release build bazel-bin points at: record (record_ios.sh --release,
# English), finish with --seam force, verify (--loop --status-bar ios --taps). Repeats up to N times (default 1) until
# verify passes. Outputs: pipeline/clips/<feature>/ios/{take.mp4,autopilot.log,taps.json} and
# pipeline/clips/<feature>/out/<feature>.ios.en.{mp4,contact.png}. Exit 0 = verify passed.
#
# The Android emulator must be stopped first (adb -s emulator-5560 emu kill) and no build may be running.
P="@PROJECT@"
source "$P/pipeline/tools/env.sh"
T="$P/telegram-ios-master"
PY="$P/pipeline/.venv/bin/python"
FEATURE="$1"; LOG="$2"; shift 2
LOOP=(); NORM=(); TRIES=1; SEAM=(); REGION=top; FIN=(); QR=(); STRINGS=(); LANG_CODE=en; PROFILE_PATH=""
while [ $# -gt 0 ]; do
  case "$1" in
    --loop) LOOP=(--loop) ;;
    --normalize) NORM=(--normalize "$2"); shift ;;
    --tries) TRIES="$2"; shift ;;
    --allow-seam) SEAM=(--allow-seam) ;;   # away_message: the sticker phase at f269 is a step off f0; --seam force then copies f0
    --region) REGION="$2"; shift ;;        # stage 2: bottom-window clips (animated_emoji, more_upload)
    --dissolve) FIN+=(--dissolve-to-start "$2"); shift ;;   # clips that loop by a dissolve (effects 16, translations 12)
    --frames) FIN+=(--frames "$2"); shift ;;
    --qr-assets) QR=(--qr-assets "$2"); shift ;;   # animated_emoji: the emoji packs (qr-studio.json) the profile installs
    --strings) STRINGS=(--strings "$2"); shift ;;  # iOS .strings UI language pack (or en-fixes.strings)
    --language) LANG_CODE="$2"; shift ;;           # language code (default: en)
    --profile) PROFILE_PATH="$2"; shift ;;         # override profile path (default: $C/profile.ios.json)
  esac
  shift
done
C="$P/pipeline/clips/$FEATURE"
[ -n "$PROFILE_PATH" ] || PROFILE_PATH="$C/profile.ios.json"
OUT_DIR="$C/ios"
[ "$LANG_CODE" = "en" ] || OUT_DIR="$C/ios/$LANG_CODE"
mkdir -p "$OUT_DIR" "$C/out"
SB=(--status-bar ios); [ "$REGION" = bottom ] && SB=()   # a bottom window shows no status bar
: > "$LOG"
for attempt in $(seq 1 $TRIES); do
  echo "== $FEATURE iOS ($LANG_CODE) attempt $attempt of $TRIES at $(date +%H:%M:%S)" >> "$LOG"
  # a failed normalize must not leave an older take.mp4 for finish/verify to pass (2026-11-15: todo's 11-05 take did)
  rm -f "$OUT_DIR/take.mp4"
  "$T/tools/promo-demo/paywall/record_ios.sh" "$C/ios" --profile "$PROFILE_PATH" --language "$LANG_CODE" "${STRINGS[@]}" --out "$OUT_DIR" --release "${QR[@]}" "${LOOP[@]}" "${NORM[@]}" >> "$LOG" 2>&1
  rec=$?
  echo "record_ios exit $rec" >> "$LOG"
  [ $rec -eq 0 ] || { echo "record_ios failed (exit $rec): no finish on attempt $attempt" >> "$LOG"; continue; }
  [ -f "$OUT_DIR/take.mp4" ] || { echo "no take.mp4" >> "$LOG"; continue; }
  # a failed finish must not leave the previous delivery's file for verify to pass (2026-11-14: it did)
  rm -f "$C/out/$FEATURE.ios.$LANG_CODE.mp4"
  if ! "$PY" "$P/pipeline/tools/finish_clip.py" finish --in "$OUT_DIR/take.mp4" --out "$C/out/$FEATURE.ios.$LANG_CODE.mp4" --region "$REGION" --taps "$OUT_DIR/taps.json" "${FIN[@]}" --seam force "${SEAM[@]}" >> "$LOG" 2>&1; then
    echo "finish_clip.py finish failed on attempt $attempt" >> "$LOG"; continue
  fi
  "$PY" "$P/pipeline/tools/finish_clip.py" verify --in "$C/out/$FEATURE.ios.$LANG_CODE.mp4" --loop "${SB[@]}" --taps "$OUT_DIR/taps.json" --sheet "$C/out/$FEATURE.ios.$LANG_CODE.contact.png" > "$LOG.verify" 2>&1
  cat "$LOG.verify" >> "$LOG"
  if grep -q "all checks passed" "$LOG.verify"; then
    echo "== $FEATURE iOS: verify passed on attempt $attempt" >> "$LOG"
    rm -f "$LOG.verify"
    exit 0
  fi
done
rm -f "$LOG.verify"
echo "== $FEATURE iOS: verify did NOT pass in $TRIES attempt(s)" >> "$LOG"
exit 1
