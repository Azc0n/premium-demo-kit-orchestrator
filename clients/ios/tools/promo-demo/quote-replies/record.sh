#!/bin/zsh
# Records the quote-replies clip end to end on its own simulator: launches the app in the offline demo mode with
# the clip's autopilot (`--demo-quote-script`), records while the app plays the choreography by itself, then cuts,
# re-times and checks the loop (finish.py).
#
#   record.sh [install] [--profile profile.de.json] [--strings de.strings --language de] [--out clip/quote-replies-de.mp4]
#
# install  first copies the fresh build (bazel-bin/Telegram/Telegram.ipa) over the installed app (CLAUDE.md recipe).
# DEMO_UDID overrides the simulator (default: "iPhone 18 Pro Quote", created by setup.sh).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
U="${DEMO_UDID:-booted}"
B=ph.telegra.Telegraph
PROFILE="$HERE/profile.json"
OUT="$HERE/clip/quote-replies.mp4"
INSTALL=0
EXTRA=()
while [ $# -gt 0 ]; do
  case "$1" in
    install) INSTALL=1 ;;
    --profile) PROFILE="${2:A}"; shift ;;
    --strings) EXTRA+=(--demo-strings "${2:A}"); shift ;;
    --language) EXTRA+=(--demo-language "$2"); shift ;;
    --out) OUT="${2:A}"; shift ;;
    *) echo "unknown argument $1"; exit 1 ;;
  esac
  shift
done
RAW="${OUT%.mp4}-raw.mp4"
mkdir -p "$(dirname "$OUT")"

xcrun simctl boot "$U" 2>/dev/null || true
xcrun simctl bootstatus "$U" -b > /dev/null
xcrun simctl status_bar "$U" override --time "9:41" --batteryState discharging --batteryLevel 100 --cellularMode active --cellularBars 4 --wifiBars 3 --operatorName ""
xcrun simctl ui "$U" appearance dark
xcrun simctl terminate "$U" "$B" 2>/dev/null || true

if [ "$INSTALL" = 1 ]; then
  STAGE=$(mktemp -d)
  unzip -q -o "$REPO/bazel-bin/Telegram/Telegram.ipa" -d "$STAGE"
  SRC="$STAGE/Payload/Telegram.app"
  [ -x "$SRC/Telegram" ] || { echo "no fresh bundle at $SRC"; exit 1; }
  if DEST="$(xcrun simctl get_app_container "$U" "$B" app 2>/dev/null)"; then
    rm -rf "$DEST" && cp -Rp "$SRC" "$DEST"
  else
    xcrun simctl install "$U" "$SRC"
  fi
  rm -rf "$STAGE"
fi

# The autopilot logs "QuoteDemo: positioned" when the chat sits at the quote (the take starts then) and
# "QuoteDemo: done" after the closing highlight has faded.
LOG=$(mktemp)
xcrun simctl spawn "$U" log stream --style compact --level default --predicate 'eventMessage CONTAINS "QuoteDemo:"' > "$LOG" 2>&1 &
LOGPID=$!
sleep 1.5
wait_for() {
  local pattern="$1" timeout="$2" waited=0
  until grep -q "$pattern" "$LOG"; do
    sleep 0.1; waited=$((waited + 1))
    if [ $waited -gt $((timeout * 10)) ]; then
      echo "timed out waiting for '$pattern'"; cat "$LOG"; kill $LOGPID 2>/dev/null; exit 1
    fi
  done
}
xcrun simctl launch "$U" "$B" --wallet-demo --demo-profile "$PROFILE" --demo-quote-script "${EXTRA[@]}" > /dev/null
wait_for "QuoteDemo: positioned" 60
xcrun simctl io "$U" recordVideo --codec h264 --force "$RAW" > /dev/null 2>&1 &
RECPID=$!
wait_for "QuoteDemo: done" 60
sleep 1.0
kill -INT $RECPID
wait $RECPID 2>/dev/null || true
kill $LOGPID 2>/dev/null || true
grep "QuoteDemo:" "$LOG" | sed -E 's/.*QuoteDemo: /  /'
rm -f "$LOG"

# t0 → the first visible motion: the profile's press plus the context gesture's 0.12 s begin delay.
LEAD_IN=$(python3 -c "import json,sys; p=json.load(open(sys.argv[1])); print(p['quoteReplies'].get('timeline', {}).get('press', 0.35) + 0.12)" "$PROFILE")
# A clip cropped to the top `usefulHeight` points in the edit: the checks look only there, and a cropped copy
# (<out>-402x<height>.mp4) is written next to the full-screen one.
CROP=()
USEFUL=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['quoteReplies'].get('usefulHeight') or '')" "$PROFILE")
if [ -n "$USEFUL" ]; then
  CROP=(--crop-height $((USEFUL * 3)) --cropped-out "${OUT%.mp4}-402x${USEFUL}.mp4")
fi
python3 "$HERE/finish.py" "$RAW" "$OUT" --lead-in "$LEAD_IN" --duration "${DEMO_DURATION:-8.0}" "${CROP[@]}"
