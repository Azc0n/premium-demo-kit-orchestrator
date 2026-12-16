#!/bin/bash
# chain_s3j.sh (2026-11-26 ~11:10): Android — 29 emoji_status with the video chat (row 60), 15 animated_emoji with the
# fox pack (REFERENCE-REVIEW), 26 wallpapers with Q23 (old wallpaper until 100 %).
P="@PROJECT@"; L="$P/pipeline/logs/s3"; PY="$P/pipeline/.venv/bin/python3"
cd @PROJECT@/tmessages-beta-private && source Tools/promo-demo/android-env.sh
rec() { local f="$1" tag="$2"; shift 2; local C="$P/pipeline/clips/$f"
  mkdir -p "$C/out/pre-s3j"; cp -c "$C/out/$f.android.en."{mp4,cut.mov,taps.json,log} "$C/out/pre-s3j/" 2>/dev/null
  "$P/pipeline/tools/rec_guard.sh" "$L/$tag.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --no-install "$@" > /dev/null 2>&1
  echo "== $f exit $? at $(date +%H:%M:%S)"; grep -vE "pushed|non monoton" "$L/$tag.log" | grep -E "rejected|holds in motion|seam:|all checks|\[FAIL\]|ERROR" | tail -5 | cut -c1-200; }
rec emoji_status es_and_row60_1 --seam force --allow-seam --skip-finish
C="$P/pipeline/clips/emoji_status"; cd "$C" && "$PY" ../../tools/finish_clip.py finish --in out/emoji_status.android.en.cut.mov --out out/emoji_status.android.en.mp4 --region top --frames 1201 --taps out/emoji_status.android.en.taps.json --dissolve-to-start 45 --seam force > "$L/es_and_row60_1.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py verify --in out/emoji_status.android.en.mp4 --loop --status-bar android --taps out/emoji_status.android.en.taps.json --sheet out/emoji_status.android.en.mp4.contact.png > "$L/es_and_row60_1.verify.log" 2>&1; grep -E "FAIL|all checks" "$L/es_and_row60_1.verify.log" | head -2
cd @PROJECT@/tmessages-beta-private
rec animated_emoji ae_and_s3_2 --seam force --allow-seam
rec wallpapers wp_and_s3_4 --seam force
echo "== chain_s3j done at $(date +%H:%M:%S)"
