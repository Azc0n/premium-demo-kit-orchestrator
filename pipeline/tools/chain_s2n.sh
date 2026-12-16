#!/bin/zsh
# 2026-11-15 ~08:40: iOS build s2_55 (demo preload margin of the chat history: CoreList rows along the flings created
# before t0) -> 23 iOS take (anchor beat 2 now) -> per-frame scroll-shift check of the flings.
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator up: stop"; exit 1; }
"$T/ios_build.sh" "$L/ios_build_s2_56.log"
grep -q "Build completed successfully" "$L/ios_build_s2_56.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_56.log" | head -8; exit 1; }
echo "== ios build ok $(date +%H:%M:%S)"
"$T/ios_take.sh" no_ads "$L/na_ios_s2_4.log" --tries 2 --region bottom --frames 280 --dissolve 12 --normalize "--anchor-beat 2 --anchor-region 0,290,402,260 --still 0.3 --threshold 40"
echo "== 23 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks|historyPreloadMargin" "$L/na_ios_s2_4.log" "$P/pipeline/clips/no_ads/ios/autopilot.log" 2>/dev/null | head -10
