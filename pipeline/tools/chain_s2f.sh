#!/bin/zsh
# 2026-11-15 ~06:45: builds (22 pm_noforwards both) -> 15 iOS re-take (emulator OFF) -> 22 iOS -> emulator -> 22 Android.
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"; TI="$P/telegram-ios-master"
echo "== builds $(date +%H:%M:%S)"
( cd "$P/tmessages-beta-private" && export ANDROID_SERIAL=emulator-5560 && source Tools/promo-demo/android-env.sh && ./gradlew -q -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$L/and_build_s2_40.log" 2>&1; echo "build exit $?" >> "$L/and_build_s2_40.log" ) &
"$T/ios_build.sh" "$L/ios_build_s2_51.log"; wait
tail -1 "$L/and_build_s2_40.log"; grep -q "Build completed successfully" "$L/ios_build_s2_51.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_51.log" | head -5; exit 1; }
echo "== builds ok $(date +%H:%M:%S)"
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator still up: stop"; exit 1; }
"$T/ios_take.sh" animated_emoji "$L/ae_ios_s2_8.log" --tries 2 --allow-seam --region bottom --qr-assets "$P/pipeline/clips/animated_emoji/ios" --normalize "--anchor-beat 2 --anchor-region 40,485,280,30 --still 2.5 --threshold 40 --no-retime"
echo "== 15 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks|verify passed|seam:" "$L/ae_ios_s2_8.log" "$L/ae_ios_s2_8.log.verify" 2>/dev/null | head -8
C="$P/pipeline/clips/pm_noforwards"
"$TI/tools/promo-demo/paywall/record_ios.sh" "$C/ios" --profile "$C/profile.ios.json" --language en --out "$C/ios" --release --normalize "--threshold 40" > "$L/pn_ios_s2_1.log" 2>&1
echo "== 22 ios record exit $? $(date +%H:%M:%S)"; grep -E "NOT OK|drop: |repeats frame" "$L/pn_ios_s2_1.log" | head -4
cd "$C" && "$PY" ../../tools/finish_clip.py scene --in ios/take.mp4 --out out/pm_noforwards.ios.en.composed.mkv --still 632 --status-frame 100 --frames 780 >> "$L/pn_ios_s2_1.log" 2>&1 && \
"$PY" ../../tools/finish_clip.py finish --in out/pm_noforwards.ios.en.composed.mkv --out out/pm_noforwards.ios.en.mp4 --region top --frames 780 --taps ios/taps.json --dissolve-to-start 12 --seam force >> "$L/pn_ios_s2_1.log" 2>&1 && \
"$PY" ../../tools/finish_clip.py verify --in out/pm_noforwards.ios.en.mp4 --loop --status-bar ios --taps ios/taps.json --sheet out/pm_noforwards.ios.en.mp4.contact.png > "$L/pn_ios_s2_1.verify" 2>&1
echo "== 22 ios finished"; grep -E "\[FAIL\]|all checks" "$L/pn_ios_s2_1.verify" | tail -3; grep -hE "menu id set|collapsed in place|footer set" ios/autopilot.log | grep -v warmup | head -3 | cut -c1-120
"$T/emu_up.sh" "$L" | tail -1
cd "$P/tmessages-beta-private"; export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh
"$T/rec_guard.sh" "$L/s2_pm_noforwards_and.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --seam none --skip-finish > /dev/null 2>&1
echo "== 22 android record exit $? $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2_pm_noforwards_and.log" | grep -E "rejected|holds in motion;" | tail -3
cd "$C" && "$PY" "$P/pipeline/stage2/pm_noforwards/android/tools/check_take.py" out/pm_noforwards.android.en.cut.mov 2>&1 | tail -6
