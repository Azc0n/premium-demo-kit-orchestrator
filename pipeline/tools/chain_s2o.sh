#!/bin/bash
# 2026-11-15 ~09:00: 20 message_privacy Android (row 50 Android: dialog animation — device-setup already sets the window /
# transition animation scales to timeScale; the Pay ring at the alert button's label centre, and_build_s2_37+):
# emulator up -> take S (owner) -> take C (sender; face B from its frames 91-179 too) -> compose -> finish -> verify.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"; T="$P/pipeline/tools"
C="$P/pipeline/clips/message_privacy"
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
"$T/emu_up.sh" "$L" | tail -2
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_mp_S.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.owner.android.json --lang enS --retries 2 --seam none --skip-finish > /dev/null 2>&1
echo "== S record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_mp_S.log" | grep -E "rejected|holds in motion;" | tail -2
"$T/rec_guard.sh" "$L/s2r_mp_C.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang enC --retries 2 --seam none --skip-finish > /dev/null 2>&1
echo "== C record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_mp_C.log" | grep -E "rejected|holds in motion;" | tail -2
cd "$C" || exit 1
"$PY" ../../tools/finish_clip.py compose --take S=out/message_privacy.android.enS.cut.mov --take B=out/message_privacy.android.enC.cut.mov --take C=out/message_privacy.android.enC.cut.mov \
    --taps S=out/message_privacy.android.enS.taps.json --taps C=out/message_privacy.android.enC.taps.json \
    --timeline "S:0-59,cube:S>B:60-90:left,B:91-179,cube:B>S:180-210:right,S:211-389,cube:S>C:390-419:left,C:420-959,cube:C>S@0:960-989:right" \
    --region top --out out/message_privacy.android.en.composed.mkv --taps-out out/message_privacy.android.en.taps.json > "$L/s2r_mp.finish.log" 2>&1
echo "== compose exit $? $(date +%H:%M:%S)"
"$PY" ../../tools/finish_clip.py finish --in out/message_privacy.android.en.composed.mkv --out out/message_privacy.android.en.mp4 --region top --frames 990 --taps out/message_privacy.android.en.taps.json --seam force >> "$L/s2r_mp.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py verify --in out/message_privacy.android.en.mp4 --loop --status-bar android --taps out/message_privacy.android.en.taps.json --sheet out/message_privacy.android.en.mp4.contact.png > "$L/s2r_mp.verify.log" 2>&1
echo "== finish $(date +%H:%M:%S)"; grep -E "\[FAIL\]|all checks" "$L/s2r_mp.verify.log" | tail -4
