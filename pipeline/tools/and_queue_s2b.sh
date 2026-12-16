#!/bin/bash
# Stage-2 Android takes queued 2026-11-15 ~03:20 (emulator up, no builds). Each through rec_guard; dissolve clips are
# recorded with --seam none --skip-finish and finished here as their NOTES say.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"
cd "$P/tmessages-beta-private"; export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh
while pgrep -f "[r]ecord_android.py" >/dev/null; do sleep 5; done
rec() { f="$1"; shift; xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
  "$P/pipeline/tools/rec_guard.sh" "$L/s2q2_$f.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$P/pipeline/clips/$f" --profile profile.android.json --lang en --retries 2 "$@" > /dev/null 2>&1
  echo "== $f record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2q2_$f.log" | grep -E "rejected|all checks|\[FAIL\]|seam:" | tail -4; }
fin() { f="$1"; shift; C="$P/pipeline/clips/$f"; SB=""; [[ " $* " == *" --region top "* ]] && SB="--status-bar android"
  "$PY" "$P/pipeline/tools/finish_clip.py" finish --in "$C/out/$f.android.en.cut.mov" --out "$C/out/$f.android.en.mp4" --taps "$C/out/$f.android.en.taps.json" "$@" > "$L/s2q2_$f.finish.log" 2>&1
  "$PY" "$P/pipeline/tools/finish_clip.py" verify --in "$C/out/$f.android.en.mp4" --loop $SB --taps "$C/out/$f.android.en.taps.json" --sheet "$C/out/$f.android.en.mp4.contact.png" > "$L/s2q2_$f.verify.log" 2>&1
  echo "== $f finished"; grep -E "\[FAIL\]|all checks" "$L/s2q2_$f.verify.log" | tail -3; }
rec animated_emoji --seam check
rec effects --seam none --skip-finish; fin effects --region top --frames 1080 --dissolve-to-start 16 --seam force
rec more_upload --seam none --allow-seam --skip-finish; fin more_upload --region bottom --frames 390 --dissolve-to-start 12 --seam force
rec translations --seam none --skip-finish; fin translations --region top --frames 540 --dissolve-to-start 12 --seam force
# 24 last_seen (DECISIONS 54 Android: Stealth Duck without Alicia's photo): new take A, the stage-1 take B, compose, finish
C="$P/pipeline/clips/last_seen"
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$P/pipeline/tools/rec_guard.sh" "$L/s2q2_last_seen_A.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.A.json --lang enA --retries 2 --seam none > /dev/null 2>&1
echo "== last_seen A record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2q2_last_seen_A.log" | grep -E "rejected|holds in motion;" | tail -3
cd "$C" && "$PY" ../../tools/finish_clip.py compose --take A=out/last_seen.android.enA.cut.mov --take B=out/last_seen.android.enB.cut.mov \
  --timeline "A:0-448, swap:A@448>B:449-481:up, B:482-958, swap:B@958>A@0:959-975:up, A@0:976-989" --region top \
  --out out/last_seen.android.en.composed.mkv --taps A=out/last_seen.android.enA.taps.json --taps B=out/last_seen.android.enB.taps.json \
  --taps-out out/last_seen.android.en.taps.json > "$L/s2q2_last_seen.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py finish --in out/last_seen.android.en.composed.mkv --out out/last_seen.android.en.mp4 --region top --frames 990 --taps out/last_seen.android.en.taps.json --seam force >> "$L/s2q2_last_seen.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py verify --in out/last_seen.android.en.mp4 --loop --status-bar android --taps out/last_seen.android.en.taps.json --sheet out/last_seen.android.en.mp4.contact.png > "$L/s2q2_last_seen.verify.log" 2>&1
echo "== last_seen finished"; grep -E "\[FAIL\]|all checks" "$L/s2q2_last_seen.verify.log" | tail -3
