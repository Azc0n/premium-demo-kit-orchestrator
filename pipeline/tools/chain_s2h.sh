#!/bin/zsh
# 2026-11-15 ~07:20: emulator off -> iOS build s2_52 (28 peer_colors: bar slides with the chat during the studio push,
# profile colour cross-fade; Sarah without phone) -> 15 iOS (warm-up glyph in the lead) -> 28 iOS -> 23 iOS (quiet host).
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"
ADB=@HOME@/Library/Android/sdk/platform-tools/adb
echo "== emulator stop $(date +%H:%M:%S)"
if pgrep -f "avd pixel-paywall" >/dev/null; then
  $ADB start-server >/dev/null 2>&1
  $ADB -s emulator-5560 emu kill >/dev/null 2>&1
  for i in $(seq 1 30); do pgrep -f "avd pixel-paywall" >/dev/null || break; sleep 2; done
fi
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator still up: stop"; exit 1; }
echo "== ios build $(date +%H:%M:%S)"
"$T/ios_build.sh" "$L/ios_build_s2_52.log"
grep -q "Build completed successfully" "$L/ios_build_s2_52.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_52.log" | head -8; exit 1; }
echo "== builds ok $(date +%H:%M:%S)"
"$T/ios_take.sh" animated_emoji "$L/ae_ios_s2_9.log" --tries 2 --allow-seam --region bottom --qr-assets "$P/pipeline/clips/animated_emoji/ios" --normalize "--anchor-beat 4 --anchor-region 40,485,280,30 --still 2.5 --threshold 40 --no-retime"
echo "== 15 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks|seam" "$L/ae_ios_s2_9.log" 2>/dev/null | head -10
"$T/ios_take.sh" peer_colors "$L/pc_ios_s2_1.log" --tries 2 --allow-seam --frames 420 --dissolve 8 --normalize "--anchor-beat 9 --anchor-region 360,590,40,10 --still 1.0 --threshold 40 --no-retime"
echo "== 28 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks|frame0_take|first_reaction" "$L/pc_ios_s2_1.log" 2>/dev/null | head -10
"$T/ios_take.sh" no_ads "$L/na_ios_s2_1.log" --tries 1 --region bottom --frames 280 --dissolve 12 --normalize "--anchor-beat 1 --anchor-region 0,290,402,260 --still 0.3 --threshold 40"
echo "== 23 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks" "$L/na_ios_s2_1.log" 2>/dev/null | head -10
