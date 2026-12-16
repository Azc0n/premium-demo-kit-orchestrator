#!/bin/bash
# 2026-11-15 ~08:15: after the 23 Android re-take: emulator off -> iOS build s2_54 (effect keys aligned to the vsync grid)
# -> 16 iOS take (normalize --allow-bad: the one 55 ms stall at the panel expand leaves no repeat in the output; verify
# judges the holds).
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"
ADB=@HOME@/Library/Android/sdk/platform-tools/adb
while pgrep -f "[c]hain_s2l.sh" >/dev/null; do sleep 5; done
echo "== emulator stop $(date +%H:%M:%S)"
$ADB start-server >/dev/null 2>&1; $ADB -s emulator-5560 emu kill >/dev/null 2>&1
for i in $(seq 1 30); do pgrep -f "avd pixel-paywall" >/dev/null || break; sleep 2; done
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator still up: stop"; exit 1; }
"$T/ios_build.sh" "$L/ios_build_s2_54.log"
grep -q "Build completed successfully" "$L/ios_build_s2_54.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_54.log" | head -8; exit 1; }
echo "== ios build ok $(date +%H:%M:%S)"
"$T/ios_take.sh" effects "$L/ef_ios_s2_6.log" --tries 2 --dissolve 16 --normalize "--anchor-beat 0 --still 1.0 --no-retime --allow-bad"
echo "== 16 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks" "$L/ef_ios_s2_6.log" 2>/dev/null | head -10
