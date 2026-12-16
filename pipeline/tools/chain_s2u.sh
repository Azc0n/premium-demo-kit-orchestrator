#!/bin/bash
# 2026-11-15 ~16:15: 29 emoji_status: ios_build_s2_60 (profileScroll starts once the expansion releases the profile) ->
# iOS take (2 tries) + local holds -> emulator up -> Android re-take on a quiet host + check_take.
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/emoji_status"
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator up: stop"; exit 1; }
"$T/ios_build.sh" "$L/ios_build_s2_60.log"
grep -q "Build completed successfully" "$L/ios_build_s2_60.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_60.log" | head -8; exit 1; }
echo "== ios build ok $(date +%H:%M:%S)"
"$T/ios_take.sh" emoji_status "$L/es_ios_s2_3.log" --tries 2 --frames 1201 --qr-assets "$C/assets" --normalize "--anchor-beat 1 --anchor-offset 0.03 --still 0.3 --threshold 40 --allow-bad"
echo "== ios take exit $? $(date +%H:%M:%S)"; grep -hE "\[FAIL\]|all checks|drop: " "$L/es_ios_s2_3.log" | tail -6
grep -h "command profileScroll" "$C/ios/autopilot.log" | grep -v "^warmup" | cut -c1-200
"$PY" "$T/local_holds.py" "$C/out/emoji_status.ios.en.mp4" --first 900 --last 1200 --scale 1 2>&1 | tail -4
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
"$T/emu_up.sh" "$L" | tail -2
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$T/rec_guard.sh" "$L/s2r_emoji_status_2.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --seam force --allow-seam > /dev/null 2>&1
echo "== android record exit $? $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2r_emoji_status_2.log" | grep -E "rejected|holds in motion;|all checks|\[FAIL\]" | tail -5
[ -f "$C/out/emoji_status.android.en.cut.mov" ] && "$PY" "$P/pipeline/stage2/emoji_status/android/tools/check_take.py" "$C/out/emoji_status.android.en.cut.mov" 2>&1 | tail -8
