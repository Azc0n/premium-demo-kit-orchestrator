#!/bin/bash
# 2026-11-15 ~09:20: and_build_s2_44 (AlertDialog: demo in/out animation of the stars dialog) -> 20 Android take C ->
# compose with the 09:00 take S -> finish -> verify.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"; T="$P/pipeline/tools"
C="$P/pipeline/clips/message_privacy"
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
./gradlew -q -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$L/and_build_s2_44.log" 2>&1 || { echo "BUILD FAILED"; grep -n "error:" "$L/and_build_s2_44.log" | head -8; exit 1; }
echo "== build ok $(date +%H:%M:%S)"
pgrep -f "avd pixel-paywall" >/dev/null || "$T/emu_up.sh" "$L" | tail -2
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
mkdir -p "$C/out/take-0906"; cp -p "$C"/out/message_privacy.android.enC.{taps.json,log,take.json} "$C"/out/message_privacy.android.en.{mp4,mp4.contact.png,taps.json} "$C/out/take-0906/" 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_mp_C2.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang enC --retries 2 --seam none --skip-finish > /dev/null 2>&1
echo "== C record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_mp_C2.log" | grep -E "rejected|holds in motion;" | tail -2
cd "$C" || exit 1
"$PY" ../../tools/finish_clip.py compose --take S=out/message_privacy.android.enS.cut.mov --take B=out/message_privacy.android.enC.cut.mov --take C=out/message_privacy.android.enC.cut.mov \
    --taps S=out/message_privacy.android.enS.taps.json --taps C=out/message_privacy.android.enC.taps.json \
    --timeline "S:0-59,cube:S>B:60-90:left,B:91-179,cube:B>S:180-210:right,S:211-389,cube:S>C:390-419:left,C:420-959,cube:C>S@0:960-989:right" \
    --region top --out out/message_privacy.android.en.composed.mkv --taps-out out/message_privacy.android.en.taps.json > "$L/s2r_mp2.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py finish --in out/message_privacy.android.en.composed.mkv --out out/message_privacy.android.en.mp4 --region top --frames 990 --taps out/message_privacy.android.en.taps.json --seam force >> "$L/s2r_mp2.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py verify --in out/message_privacy.android.en.mp4 --loop --status-bar android --taps out/message_privacy.android.en.taps.json --sheet out/message_privacy.android.en.mp4.contact.png > "$L/s2r_mp2.verify.log" 2>&1
echo "== finish $(date +%H:%M:%S)"; grep -E "\[FAIL\]|all checks" "$L/s2r_mp2.verify.log" | tail -4
