#!/bin/bash
# 2026-11-15 ~08:00: 23 Android re-take (reaction pills: the pack's 'Реакция MINI' TGS as centre icons) -> emulator off ->
# iOS build s2_53 (16 effects: message effects from prerendered frames on the render server) -> 16 iOS take.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"; T="$P/pipeline/tools"
ADB=@HOME@/Library/Android/sdk/platform-tools/adb
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_no_ads_2.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$P/pipeline/clips/no_ads" --lang en --retries 2 --profile profile.android.json --seam none --skip-finish > /dev/null 2>&1
echo "== no_ads record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_no_ads_2.log" | grep -E "rejected|holds in motion;" | tail -3
C="$P/pipeline/clips/no_ads"
"$PY" "$T/finish_clip.py" finish --in "$C/out/no_ads.android.en.cut.mov" --out "$C/out/no_ads.android.en.mp4" --taps "$C/out/no_ads.android.en.taps.json" --region bottom --frames 280 --dissolve-to-start 12 --seam force --allow-seam > "$L/s2r_no_ads_2.finish.log" 2>&1
"$PY" "$T/finish_clip.py" verify --in "$C/out/no_ads.android.en.mp4" --loop --taps "$C/out/no_ads.android.en.taps.json" --sheet "$C/out/no_ads.android.en.mp4.contact.png" > "$L/s2r_no_ads_2.verify.log" 2>&1
echo "== no_ads finished $(date +%H:%M:%S)"; grep -E "\[FAIL\]|all checks" "$L/s2r_no_ads_2.verify.log" | tail -3
echo "== emulator stop $(date +%H:%M:%S)"
$ADB start-server >/dev/null 2>&1; $ADB -s emulator-5560 emu kill >/dev/null 2>&1
for i in $(seq 1 30); do pgrep -f "avd pixel-paywall" >/dev/null || break; sleep 2; done
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator still up: stop"; exit 1; }
echo "== ios build $(date +%H:%M:%S)"
"$T/ios_build.sh" "$L/ios_build_s2_53.log"
grep -q "Build completed successfully" "$L/ios_build_s2_53.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_53.log" | head -8; exit 1; }
echo "== ios build ok $(date +%H:%M:%S)"
"$T/ios_take.sh" effects "$L/ef_ios_s2_5.log" --tries 2 --dissolve 16 --normalize "--anchor-beat 0 --still 1.0 --no-retime"
echo "== 16 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks|effect:" "$L/ef_ios_s2_5.log" "$P/pipeline/clips/effects/ios/autopilot.log" 2>/dev/null | head -12
