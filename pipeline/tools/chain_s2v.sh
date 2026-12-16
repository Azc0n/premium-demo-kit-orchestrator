#!/bin/bash
# 2026-11-15 ~16:30: 26 wallpapers stage 2 (wf_08548326-d30, applied): builds (and_build_s2_48 + ios_build_s2_61) ->
# Android take (+ staged check_take) -> emulator off -> iOS take, re-finish with taps.final.json, verify, checks.
P="@PROJECT@"; L="$P/pipeline/logs"; T="$P/pipeline/tools"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/wallpapers"; S="$P/pipeline/stage2/wallpapers"; ADB=@HOME@/Library/Android/sdk/platform-tools/adb
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
echo "== builds $(date +%H:%M:%S)"
( ./gradlew -q -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$L/and_build_s2_48.log" 2>&1; echo "build exit $?" >> "$L/and_build_s2_48.log" ) &
"$T/ios_build.sh" "$L/ios_build_s2_61.log"; wait
grep -q "build exit 0" "$L/and_build_s2_48.log" || { echo "ANDROID BUILD FAILED"; grep -n "error:" "$L/and_build_s2_48.log" | head -8; exit 1; }
grep -q "Build completed successfully" "$L/ios_build_s2_61.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_61.log" | head -8; exit 1; }
echo "== builds ok $(date +%H:%M:%S)"
mkdir -p "$C/out/stage1-android"; mv "$C/out/wallpapers.android.en."* "$C/out/stage1-android/" 2>/dev/null
pgrep -f "avd pixel-paywall" >/dev/null || "$T/emu_up.sh" "$L" | tail -2
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_wallpapers.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --seam force > /dev/null 2>&1
echo "== android record exit $? $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_wallpapers.log" | grep -E "rejected|holds in motion;|all checks|\[FAIL\]|seam" | tail -6
[ -f "$C/out/wallpapers.android.en.cut.mov" ] && "$PY" "$S/android/tools/check_take.py" "$C/out/wallpapers.android.en.cut.mov" 2>&1 | tail -10
echo "== emulator stop $(date +%H:%M:%S)"
$ADB start-server >/dev/null 2>&1; $ADB -s emulator-5560 emu kill >/dev/null 2>&1
for i in $(seq 1 30); do pgrep -f "avd pixel-paywall" >/dev/null || break; sleep 2; done
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator still up: stop"; exit 1; }
"$T/ios_take.sh" wallpapers "$L/wp_ios_s2_1.log" --tries 2 --frames 930 --qr-assets "$P/telegram-ios-master/tools/promo-demo/qr-studio/assets" --normalize "--anchor-beat 5 --anchor-region 0,54,402,64 --still 0.3 --threshold 40 --no-retime"
echo "== ios take exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks" "$L/wp_ios_s2_1.log" | tail -6
if [ -f "$C/ios/take.mp4" ]; then
  "$PY" "$T/finish_clip.py" finish --in "$C/ios/take.mp4" --out "$C/out/wallpapers.ios.en.mp4" --region top --frames 930 --taps "$S/ios/taps.final.json" --seam force > "$L/wp_ios_s2_1.finish2.log" 2>&1
  "$PY" "$T/finish_clip.py" verify --in "$C/out/wallpapers.ios.en.mp4" --loop --status-bar ios --taps "$S/ios/taps.final.json" --sheet "$C/out/wallpapers.ios.en.contact.png" 2>&1 | grep -E "\[FAIL\]|all checks" | head -4
  "$PY" "$S/ios/check_take.py" "$C/out/wallpapers.ios.en.mp4" 2>&1 | tail -8
fi
