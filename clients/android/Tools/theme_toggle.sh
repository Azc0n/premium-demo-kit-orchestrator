#!/usr/bin/env bash
# Switches the app's day/night theme over adb (debug builds only, see LaunchActivity.registerDebugThemeReceiver).
#
#   Tools/theme_toggle.sh                      toggle day <-> night with the circular reveal (like the in-app button)
#   Tools/theme_toggle.sh night fade           switch to night with the crossfade animation
#   Tools/theme_toggle.sh day instant          switch to day without animation
#   Tools/theme_toggle.sh keys                 log color keys currently on screen (adb logcat -s tmessages)
#   Tools/theme_toggle.sh rebuild              recreate all fragment views in the current theme (reference for theme_verify.sh)
#   Tools/theme_toggle.sh system               toggle the device dark mode (app follows it when Night mode = System)
#   Tools/theme_toggle.sh toggle reveal --loop 10 --interval 2   toggle 10 times, every 2 seconds
#
# Options: -s <serial> (device), -p <package> (default: first installed of org.telegram.messenger.beta / .web / org.telegram.messenger)
set -euo pipefail

MODE=toggle
STYLE=reveal
LOOP=1
INTERVAL=1.5
PKG=""
ADB=(adb)

POSITIONAL=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        -s) ADB=(adb -s "$2"); shift 2 ;;
        -p) PKG="$2"; shift 2 ;;
        --loop) LOOP="$2"; shift 2 ;;
        --interval) INTERVAL="$2"; shift 2 ;;
        -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
        *) POSITIONAL+=("$1"); shift ;;
    esac
done
[[ ${#POSITIONAL[@]} -ge 1 ]] && MODE="${POSITIONAL[0]}"
[[ ${#POSITIONAL[@]} -ge 2 ]] && STYLE="${POSITIONAL[1]}"

case "$MODE" in toggle|day|night|keys|rebuild|system) ;; *) echo "unknown mode: $MODE (toggle|day|night|keys|rebuild|system)" >&2; exit 1 ;; esac
case "$STYLE" in reveal|fade|instant) ;; *) echo "unknown style: $STYLE (reveal|fade|instant)" >&2; exit 1 ;; esac

if [[ -z "$PKG" && "$MODE" != system ]]; then
    INSTALLED="$("${ADB[@]}" shell pm list packages org.telegram.messenger | tr -d '\r' | sed 's/^package://')"
    for candidate in org.telegram.messenger.beta org.telegram.messenger.web org.telegram.messenger; do
        if grep -qx "$candidate" <<< "$INSTALLED"; then PKG="$candidate"; break; fi
    done
    if [[ -z "$PKG" ]]; then echo "no Telegram package installed on the device" >&2; exit 1; fi
fi

for ((i = 1; i <= LOOP; i++)); do
    if [[ "$MODE" == system ]]; then
        CURRENT="$("${ADB[@]}" shell cmd uimode night | tr -d '\r')"
        if [[ "$CURRENT" == *yes* ]]; then NEXT=no; else NEXT=yes; fi
        "${ADB[@]}" shell cmd uimode night "$NEXT" > /dev/null
        echo "device dark mode: $NEXT"
    else
        "${ADB[@]}" shell am broadcast -a org.telegram.messenger.DEBUG_THEME -p "$PKG" --es mode "$MODE" --es style "$STYLE" > /dev/null
        echo "$PKG: $MODE ($STYLE)"
        if [[ "$MODE" == keys ]]; then
            sleep 0.5
            "${ADB[@]}" logcat -d -s tmessages | grep "DEBUG_THEME keys" | tail -1
        fi
    fi
    if (( i < LOOP )); then sleep "$INTERVAL"; fi
done
