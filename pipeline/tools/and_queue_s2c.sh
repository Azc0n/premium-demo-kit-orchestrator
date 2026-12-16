#!/bin/bash
# Stage-2 Android takes after the iOS queue (2026-11-15 ~04:00): emulator up, then 15 / 18 / 24 B / 21.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"
"$P/pipeline/tools/emu_up.sh" "$L" | tail -2
cd "$P/tmessages-beta-private"; export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh
while pgrep -f "[r]ecord_android.py" >/dev/null; do sleep 5; done
rec() { f="$1"; lg="$2"; shift 2; xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
  "$P/pipeline/tools/rec_guard.sh" "$L/$lg.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$P/pipeline/clips/$f" --lang en --retries 2 "$@" > /dev/null 2>&1
  echo "== $f ($lg) record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/$lg.log" | grep -E "rejected|all checks|\[FAIL\]|seam:" | tail -4; }
fin() { f="$1"; lg="$2"; shift 2; C="$P/pipeline/clips/$f"; SB=""; [[ " $* " == *" --region top "* ]] && SB="--status-bar android"
  "$PY" "$P/pipeline/tools/finish_clip.py" finish --in "$C/out/$f.android.en.cut.mov" --out "$C/out/$f.android.en.mp4" --taps "$C/out/$f.android.en.taps.json" "$@" > "$L/$lg.finish.log" 2>&1
  "$PY" "$P/pipeline/tools/finish_clip.py" verify --in "$C/out/$f.android.en.mp4" --loop $SB --taps "$C/out/$f.android.en.taps.json" --sheet "$C/out/$f.android.en.mp4.contact.png" > "$L/$lg.verify.log" 2>&1
  echo "== $f finished"; grep -E "\[FAIL\]|all checks" "$L/$lg.verify.log" | tail -3; }
rec animated_emoji s2q3_animated_emoji --profile profile.android.json --seam check
rec more_upload s2q3_more_upload --profile profile.android.json --seam none --allow-seam --skip-finish; fin more_upload s2q3_more_upload --region bottom --frames 390 --dissolve-to-start 12 --seam force
rec saved_tags s2q3_saved_tags --profile profile.android.json --seam none --skip-finish; fin saved_tags s2q3_saved_tags --region top --frames 601 --seam force
# 24 last_seen: take B again (the stage-1 B carried the emulator's cutout and corners: row 9), compose with the new A
C="$P/pipeline/clips/last_seen"
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$P/pipeline/tools/rec_guard.sh" "$L/s2q3_last_seen_B.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.B.json --lang enB --retries 2 --seam none > /dev/null 2>&1
echo "== last_seen B record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/s2q3_last_seen_B.log" | grep -E "rejected|holds in motion;" | tail -3
cd "$C" && "$PY" ../../tools/finish_clip.py compose --take A=out/last_seen.android.enA.cut.mov --take B=out/last_seen.android.enB.cut.mov \
  --timeline "A:0-448, swap:A@448>B:449-481:up, B:482-958, swap:B@958>A@0:959-975:up, A@0:976-989" --region top \
  --out out/last_seen.android.en.composed.mkv --taps A=out/last_seen.android.enA.taps.json --taps B=out/last_seen.android.enB.taps.json \
  --taps-out out/last_seen.android.en.taps.json > "$L/s2q3_last_seen.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py finish --in out/last_seen.android.en.composed.mkv --out out/last_seen.android.en.mp4 --region top --frames 990 --taps out/last_seen.android.en.taps.json --seam force >> "$L/s2q3_last_seen.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py verify --in out/last_seen.android.en.mp4 --loop --status-bar android --taps out/last_seen.android.en.taps.json --sheet out/last_seen.android.en.mp4.contact.png > "$L/s2q3_last_seen.verify.log" 2>&1
echo "== last_seen finished"; grep -E "\[FAIL\]|all checks" "$L/s2q3_last_seen.verify.log" | tail -3
