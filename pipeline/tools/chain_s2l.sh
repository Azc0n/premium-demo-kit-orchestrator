#!/bin/bash
# 2026-11-15 ~08:10: after the iOS takes: emulator up -> 23 Android re-take with the emoji TGS reaction icons (the MINI
# centre icons left the pills empty) -> finish -> verify.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"; T="$P/pipeline/tools"
while pgrep -f "[c]hain_s2k.sh" >/dev/null; do sleep 5; done
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
"$T/emu_up.sh" "$L" | tail -2
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_no_ads_3.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$P/pipeline/clips/no_ads" --lang en --retries 2 --profile profile.android.json --seam none --skip-finish > /dev/null 2>&1
echo "== no_ads record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_no_ads_3.log" | grep -E "rejected|holds in motion;" | tail -3
C="$P/pipeline/clips/no_ads"
"$PY" "$T/finish_clip.py" finish --in "$C/out/no_ads.android.en.cut.mov" --out "$C/out/no_ads.android.en.mp4" --taps "$C/out/no_ads.android.en.taps.json" --region bottom --frames 280 --dissolve-to-start 12 --seam force --allow-seam > "$L/s2r_no_ads_3.finish.log" 2>&1
"$PY" "$T/finish_clip.py" verify --in "$C/out/no_ads.android.en.mp4" --loop --taps "$C/out/no_ads.android.en.taps.json" --sheet "$C/out/no_ads.android.en.mp4.contact.png" > "$L/s2r_no_ads_3.verify.log" 2>&1
echo "== no_ads finished $(date +%H:%M:%S)"; grep -E "\[FAIL\]|all checks" "$L/s2r_no_ads_3.verify.log" | tail -3
