#!/bin/zsh
# 2026-11-15 ~16:00: 29 iOS profileScroll diagnostic: ios_build_s2_59 -> take (one attempt) -> the wait log lines.
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"; C="$P/pipeline/clips/emoji_status"
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator up: stop"; exit 1; }
"$T/ios_build.sh" "$L/ios_build_s2_59.log"
grep -q "Build completed successfully" "$L/ios_build_s2_59.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_59.log" | head -8; exit 1; }
echo "== ios build ok $(date +%H:%M:%S)"
"$T/ios_take.sh" emoji_status "$L/es_ios_s2_2.log" --tries 1 --frames 1201 --qr-assets "$C/assets" --normalize "--anchor-beat 1 --anchor-offset 0.03 --still 0.3 --threshold 40 --allow-bad"
echo "== ios take exit $? $(date +%H:%M:%S)"
grep -h "profileScroll" "$C/ios/autopilot.log" | cut -c1-220
