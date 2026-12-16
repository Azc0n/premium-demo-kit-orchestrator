#!/bin/bash
# chain_s3g.sh (2026-11-26 ~02:10): Android Q batch — 05 greeting_message (Q3/Q4/Q5), Q1 'Today' pill on 04, 10, 11, 14, 15, 19.
P="@PROJECT@"; L="$P/pipeline/logs/s3"; PY="$P/pipeline/.venv/bin/python3"
cd @PROJECT@/tmessages-beta-private && source Tools/promo-demo/android-env.sh
rec() { # rec <clip> <tag> [extra recorder args]
  local f="$1" tag="$2"; shift 2; local C="$P/pipeline/clips/$f"
  mkdir -p "$C/out/pre-s3-android"; cp -c "$C/out/$f.android.en."* "$C/out/pre-s3-android/" 2>/dev/null
  "$P/pipeline/tools/rec_guard.sh" "$L/$tag.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --no-install "$@" > /dev/null 2>&1
  echo "== $f exit $? at $(date +%H:%M:%S)"; grep -vE "pushed|non monoton" "$L/$tag.log" | grep -E "rejected|holds in motion|seam:|all checks|\[FAIL\]|ERROR" | tail -5 | cut -c1-200
}
rec greeting_message gm_and_s3_1 --seam force --allow-seam
rec away_message am_and_s3_1 --seam force --allow-seam
rec business_bots bb_and_s3_1 --seam force --allow-seam
rec quick_replies qr_and_s3_1 --seam force --allow-seam
rec ai_compose ac_and_s3_1 --seam force --allow-seam
rec animated_emoji ae_and_s3_1 --seam force --allow-seam
rec translations tr_and_s3_1 --seam none --skip-finish
C="$P/pipeline/clips/translations"; cd "$C" && "$PY" ../../tools/finish_clip.py finish --in out/translations.android.en.cut.mov --out out/translations.android.en.mp4 --region top --frames 540 --taps out/translations.android.en.taps.json --dissolve-to-start 12 --seam force > "$L/tr_and_s3_1.finish.log" 2>&1
"$PY" ../../tools/finish_clip.py verify --in out/translations.android.en.mp4 --loop --status-bar android --taps out/translations.android.en.taps.json --sheet out/translations.android.en.mp4.contact.png > "$L/tr_and_s3_1.verify.log" 2>&1; grep -E "FAIL|all checks" "$L/tr_and_s3_1.verify.log" | head -3
echo "== chain_s3g done at $(date +%H:%M:%S)"
