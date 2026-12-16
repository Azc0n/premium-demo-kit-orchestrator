#!/bin/bash
# 2026-11-15 ~11:35: 22 Android with the dust window cut to the rows' band (the full-screen window shifted the whole
# frame ~1 level for single frames): build s2_45 -> emulator up -> take -> check_take -> corrected taps -> scene ->
# finish -> verify (into out/; the delivered take's files are in out/take2-0722/).
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"; T="$P/pipeline/tools"
C="$P/pipeline/clips/pm_noforwards"
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
./gradlew -q -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$L/and_build_s2_45.log" 2>&1 || { echo "BUILD FAILED"; grep -n "error:" "$L/and_build_s2_45.log" | head -8; exit 1; }
echo "== build ok $(date +%H:%M:%S)"
pgrep -f "avd pixel-paywall" >/dev/null || "$T/emu_up.sh" "$L" | tail -2
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_pm_noforwards_w.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --seam none --skip-finish > /dev/null 2>&1
echo "== record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_pm_noforwards_w.log" | grep -E "rejected|holds in motion;" | tail -2
cd "$C" || exit 1
"$PY" "$P/pipeline/stage2/pm_noforwards/android/tools/check_take.py" out/pm_noforwards.android.en.cut.mov 2>&1 | tail -6
cp -p out/take2-0722/pm_noforwards.android.en.taps.json out/pm_noforwards.android.en.taps.json
"$PY" ../../tools/finish_clip.py scene --in out/pm_noforwards.android.en.cut.mov --out out/pm_noforwards.android.en.composed.mkv --still 632 --status-frame 100 --status-height 40 --frames 780 > "$L/pn_and_s2_4.finish.log" 2>&1 && \
"$PY" ../../tools/finish_clip.py finish --in out/pm_noforwards.android.en.composed.mkv --out out/pm_noforwards.android.en.w.mp4 --region top --frames 780 --taps out/pm_noforwards.android.en.taps.json --dissolve-to-start 12 --seam force >> "$L/pn_and_s2_4.finish.log" 2>&1 && \
"$PY" ../../tools/finish_clip.py verify --in out/pm_noforwards.android.en.w.mp4 --loop --status-bar android --taps out/pm_noforwards.android.en.taps.json --sheet out/pm_noforwards.android.en.w.contact.png > "$L/pn_and_s2_4.verify" 2>&1
echo "== finish exit $? $(date +%H:%M:%S)"; grep -E "FAIL|all checks" "$L/pn_and_s2_4.verify" | head -4
