#!/bin/bash
# 2026-11-15 ~12:40: 25 rich_formatting stage 2 (wf_291a339f-981, applied): builds (and_build_s2_46 + ios_build_s2_57)
# -> Android take (records, finishes and verifies itself) -> emulator off -> iOS take + check_take + local holds.
P="@PROJECT@"; L="$P/pipeline/logs"; T="$P/pipeline/tools"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/rich_formatting"; ADB=@HOME@/Library/Android/sdk/platform-tools/adb
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
echo "== builds $(date +%H:%M:%S)"
( ./gradlew -q -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$L/and_build_s2_46.log" 2>&1; echo "build exit $?" >> "$L/and_build_s2_46.log" ) &
"$T/ios_build.sh" "$L/ios_build_s2_57.log"; wait
tail -1 "$L/and_build_s2_46.log"; grep -q "build exit 0" "$L/and_build_s2_46.log" || { echo "ANDROID BUILD FAILED"; grep -n "error:" "$L/and_build_s2_46.log" | head -8; exit 1; }
grep -q "Build completed successfully" "$L/ios_build_s2_57.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_57.log" | head -8; exit 1; }
echo "== builds ok $(date +%H:%M:%S)"
mkdir -p "$C/out/stage1-android"; mv "$C/out/rich_formatting.android.en."* "$C/out/stage1-android/" 2>/dev/null
pgrep -f "avd pixel-paywall" >/dev/null || "$T/emu_up.sh" "$L" | tail -2
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_rich_formatting.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --seam force --allow-seam > /dev/null 2>&1
echo "== android record exit $? $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_rich_formatting.log" | grep -E "rejected|holds in motion;|all checks|\[FAIL\]" | tail -5
grep -hE '"composer maxLines"|"scroll toEnd"' "$C/out/rich_formatting.android.en.log" | head -4 | cut -c1-200
echo "== emulator stop $(date +%H:%M:%S)"
$ADB start-server >/dev/null 2>&1; $ADB -s emulator-5560 emu kill >/dev/null 2>&1
for i in $(seq 1 30); do pgrep -f "avd pixel-paywall" >/dev/null || break; sleep 2; done
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator still up: stop"; exit 1; }
"$T/ios_take.sh" rich_formatting "$L/rf_ios_s2_1.log" --tries 2 --allow-seam --normalize "--anchor-beat 4 --anchor-region 0,420,402,183 --still 0.3 --threshold 40"
echo "== ios take exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks" "$L/rf_ios_s2_1.log" | head -8
grep -hE "richEditorScroll|richEditorReveal|demoWrapInsert|italic" "$C/ios/autopilot.log" | head -8 | cut -c1-200
"$PY" "$P/pipeline/stage2/rich_formatting/ios/check_take.py" "$C/out/rich_formatting.ios.en.mp4" --log "$C/ios/autopilot.log" 2>&1 | tail -12
