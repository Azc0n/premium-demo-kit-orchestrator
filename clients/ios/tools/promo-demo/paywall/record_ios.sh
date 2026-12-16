#!/bin/zsh
# Records one Premium paywall clip from the real app in its offline demo mode, driven by the clip's script.json
# (pipeline/docs/script-schema.md) through the generic script autopilot (docs/promo-demos.md, "Generic script
# autopilot"), on the "iPhone 18 Pro Paywall" simulator:
#
#   record_ios.sh <clip dir> [--profile p.json] [--strings xx.strings] [--language xx] [--qr-assets dir] [--release] [--udid U]
#                 [--no-install] [--out <dir>] [--loop] [--normalize "<normalize_take.py options>"]
#
# <clip dir> holds script.json. Outputs (in <clip dir>, or <clip dir>/<language> with --language, or --out):
#   autopilot.log   what the app did: positioned/go/beat/geometry/done lines, in clip seconds
#   taps.json       the visible finger beats for the finisher's tap overlay
#   take.raw.mp4    the simctl recording (variable frame rate)
#   take.mp4        the constant 60 fps 1206×2622 intermediate (normalize_take.py), plus take.json (its summary)
#   final.mp4       when pipeline/tools/finish_clip.py and its numpy/Pillow are available
#
# --profile   the demo profile (default tools/promo-demo/appstore/profile.json)
# --strings   an iOS .strings file for another UI language (--demo-strings), with --language xx (--demo-language)
# --release   install the release_sim_arm64 build (default: the debug build); bazel-bin follows the LAST built
#             configuration, so the script checks it points at the right one
# --udid      the simulator (default: $DEMO_UDID, the saved "iPhone 18 Pro Paywall", or a new one)
# --no-install  keep the installed app
# --loop      ask normalize_take.py to check the loop seam
# --normalize extra options for normalize_take.py, one string (e.g. "--anchor-beat 3 --anchor-region 0,520,402,83
#             --still 0.15" for a clip whose screen never rests)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd -P)"
B="${DEMO_BUNDLE_ID:-ph.telegra.Telegraph}"
SIM_NAME="iPhone 18 Pro Paywall"
SAVED_UDID_FILE="$REPO/../../pipeline/tools/sim-udid.txt"
PROFILE="$REPO/tools/promo-demo/appstore/profile.json"
CLIP=""
OUT=""
LANGUAGE=""
RELEASE=0
INSTALL=1
LOOP=()
NORMALIZE_ARGS=()
U="${DEMO_UDID:-}"
EXTRA=()
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) PROFILE="${2:A}"; shift ;;
    --strings) EXTRA+=(--demo-strings "${2:A}"); shift ;;
    --qr-assets) EXTRA+=(--demo-qr-assets "${2:A}"); shift ;;   # animated_emoji: a qr-studio.json of installed emoji packs
    --language) LANGUAGE="$2"; EXTRA+=(--demo-language "$2"); shift ;;
    --release) RELEASE=1 ;;
    --udid) U="$2"; shift ;;
    --no-install) INSTALL=0 ;;
    --out) OUT="${2:A}"; shift ;;
    --loop) LOOP=(--loop) ;;
    --normalize) NORMALIZE_ARGS+=(${=2}); shift ;;
    -*) echo "unknown option $1"; exit 1 ;;
    *) CLIP="${1:A}" ;;
  esac
  shift
done
[ -n "$CLIP" ] || { echo "usage: record_ios.sh <clip dir> [--profile p.json] [--strings xx.strings] [--language xx] [--release]"; exit 1; }
SCRIPT="$CLIP/script.json"
[ -f "$SCRIPT" ] || { echo "no script.json in $CLIP"; exit 1; }
[ -f "$PROFILE" ] || { echo "no profile at $PROFILE"; exit 1; }
if [ -z "$OUT" ]; then
  if [ -n "$LANGUAGE" ]; then OUT="$CLIP/$LANGUAGE"; else OUT="$CLIP"; fi
fi
mkdir -p "$OUT"

read -r DURATION LEAD TAIL THEME REGION <<< "$(python3 -c "
import json, sys
s = json.load(open(sys.argv[1]))
print(s.get('duration', 0), s.get('lead', 0.5), s.get('tail', 0.5), s.get('theme', 'dark'), s.get('region', 'top'))
" "$SCRIPT")"
echo "clip $(basename "$CLIP"): duration ${DURATION}s lead ${LEAD}s tail ${TAIL}s theme $THEME region $REGION"

# --- the simulator ---------------------------------------------------------------------------------------------
if [ -z "$U" ] && [ -f "$SAVED_UDID_FILE" ]; then
  U="$(tr -d '[:space:]' < "$SAVED_UDID_FILE")"
  xcrun simctl list devices -j | python3 -c "import json,sys; d=json.load(sys.stdin); print(any(x['udid']=='$U' for v in d['devices'].values() for x in v))" | grep -q True || U=""
fi
if [ -z "$U" ]; then
  U="$(xcrun simctl list devices -j | python3 -c "
import json, sys
d = json.load(sys.stdin)
for runtime, devices in d['devices'].items():
    for x in devices:
        if x['name'] == '$SIM_NAME' and x.get('isAvailable', True):
            print(x['udid']); sys.exit(0)
")"
fi
if [ -z "$U" ]; then
  echo "creating the simulator $SIM_NAME (iOS 27.0)"
  U="$(xcrun simctl create "$SIM_NAME" com.apple.CoreSimulator.SimDeviceType.iPhone-18-Pro com.apple.CoreSimulator.SimRuntime.iOS-27-2)"
  xcrun simctl boot "$U"
  xcrun simctl bootstatus "$U" -b > /dev/null
  xcrun simctl spawn "$U" defaults write .GlobalPreferences AppleLocale -string en_US
  xcrun simctl spawn "$U" defaults write .GlobalPreferences AppleLanguages -array en
  xcrun simctl spawn "$U" defaults write .GlobalPreferences AppleICUForce12HourTime -bool true
  xcrun simctl shutdown "$U"
fi
xcrun simctl boot "$U" 2>/dev/null || true
xcrun simctl bootstatus "$U" -b > /dev/null
xcrun simctl status_bar "$U" override --time "9:41" --batteryState discharging --batteryLevel 100 --cellularMode active --cellularBars 4 --wifiBars 3 --operatorName ""
case "$THEME" in
  light) xcrun simctl ui "$U" appearance light ;;
  *) xcrun simctl ui "$U" appearance dark ;;
esac
xcrun simctl terminate "$U" "$B" 2>/dev/null || true
echo "simulator $U"

# --- the app ---------------------------------------------------------------------------------------------------
if [ "$INSTALL" = 1 ]; then
  IPA="$REPO/bazel-bin/Telegram/Telegram.ipa"
  WANT="-dbg-"; [ "$RELEASE" = 1 ] && WANT="-opt-"
  BIN_TARGET="$(readlink "$REPO/bazel-bin" || true)"
  case "$BIN_TARGET" in
    *ios_sim_arm64*"$WANT"*) ;;
    *)
      # bazel-bin follows the last build; look for the wanted simulator configuration's own output.
      ALT="$(ls -t "$REPO"/bazel-out/ios_sim_arm64*"$WANT"*/bin/Telegram/Telegram.ipa 2>/dev/null | head -1 || true)"
      if [ -n "$ALT" ]; then
        echo "bazel-bin points at $BIN_TARGET; installing $ALT"
        IPA="$ALT"
      else
        echo "no $([ "$RELEASE" = 1 ] && echo release || echo debug) simulator build found (bazel-bin -> $BIN_TARGET)"; exit 1
      fi ;;
  esac
  STAGE=$(mktemp -d)
  unzip -q -o "$IPA" -d "$STAGE"
  SRC="$STAGE/Payload/Telegram.app"
  [ -x "$SRC/Telegram" ] || { echo "no fresh bundle in $IPA"; rm -rf "$STAGE"; exit 1; }
  if DEST="$(xcrun simctl get_app_container "$U" "$B" app 2>/dev/null)"; then
    rm -rf "$DEST" && cp -Rp "$SRC" "$DEST"
  else
    xcrun simctl install "$U" "$SRC"
    xcrun simctl privacy "$U" grant photos "$B" 2>/dev/null || true
  fi
  rm -rf "$STAGE"
  echo "installed $IPA"
fi

# voice_to_text: the composer's mic records on the simulator (the Mac's input); granted every run (idempotent)
xcrun simctl privacy "$U" grant microphone "$B" 2>/dev/null || true

# --- the take --------------------------------------------------------------------------------------------------
LOG="$OUT/autopilot.log"
rm -f "$LOG" "$OUT/taps.json" "$OUT/take.raw.mp4"
wait_for() {
  local pattern="$1" timeout="$2" waited=0
  until [ -f "$LOG" ] && grep -q "$pattern" "$LOG"; do
    if [ -f "$LOG" ] && grep -q "^error:" "$LOG"; then
      echo "the autopilot failed:"; grep "^error:" "$LOG"; return 1
    fi
    sleep 0.1; waited=$((waited + 1))
    if [ $waited -gt $((timeout * 10)) ]; then
      echo "timed out waiting for '$pattern'"; [ -f "$LOG" ] && tail -20 "$LOG"; return 1
    fi
  done
}
stop_recording() {
  if [ -n "${RECPID:-}" ]; then
    kill -INT "$RECPID" 2>/dev/null || true
    wait "$RECPID" 2>/dev/null || true
    RECPID=""
  fi
}
xcrun simctl launch "$U" "$B" --wallet-demo --demo-profile "$PROFILE" --demo-script "$SCRIPT" --demo-script-out "$OUT" "${EXTRA[@]}" > /dev/null
echo "launched; waiting for the start state$(python3 -c "import json,sys; print(' (with warm-up)' if json.load(open(sys.argv[1])).get('warmup') else '')" "$SCRIPT")"
wait_for "^positioned" 240 || exit 1
xcrun simctl io "$U" recordVideo --codec h264 --force "$OUT/take.raw.mp4" > /dev/null 2>&1 &
RECPID=$!
# The recorder needs a moment before its first frame; the app waits for `go` (10 s at most) before its lead.
sleep 1.5
xcrun simctl spawn "$U" notifyutil -p ph.telegra.demo.scriptGo
echo "recording"
if ! wait_for "^done" $(python3 -c "print(int($DURATION + $LEAD + $TAIL + 30))"); then
  stop_recording; exit 1
fi
sleep 0.6
stop_recording
echo "--- autopilot.log (recorded pass)"
grep -v "^warmup " "$LOG" | sed -E 's/^/  /'
if grep -q "^error:" "$LOG"; then
  echo "the take was aborted by the autopilot (see error: above)"; exit 1
fi

# --- the intermediate ------------------------------------------------------------------------------------------
echo "--- normalize"
python3 "$HERE/normalize_take.py" "$OUT" "${LOOP[@]}" "${NORMALIZE_ARGS[@]}" || { echo "normalize_take.py failed (exit $?)"; exit 2; }
[ -f "$OUT/taps.json" ] && echo "taps.json: $(python3 -c "import json,sys; print(len(json.load(open(sys.argv[1]))['taps']))" "$OUT/taps.json") taps beside $OUT/take.mp4"

# --- the delivery, when the finisher is here -------------------------------------------------------------------
FINISH="$REPO/../../pipeline/tools/finish_clip.py"
if [ -f "$FINISH" ]; then
  PY=python3; [ -x "$REPO/../../pipeline/.venv/bin/python3" ] && PY="$REPO/../../pipeline/.venv/bin/python3"   # project venv with numpy + Pillow
  if "$PY" -c "import numpy, PIL" 2>/dev/null; then
    echo "--- finish_clip.py ($PY)"
    "$PY" "$FINISH" finish --in "$OUT/take.mp4" --out "$OUT/final.mp4" --taps "$OUT/taps.json" --region "$REGION" || echo "finish_clip.py failed (exit $?); the intermediate is $OUT/take.mp4"
  else
    echo "finish_clip.py is at $FINISH but python3 lacks numpy/Pillow; stopping after the intermediate $OUT/take.mp4"
  fi
else
  echo "no finisher at $FINISH; the intermediate is $OUT/take.mp4"
fi
