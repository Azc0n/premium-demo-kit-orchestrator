#!/bin/bash
# chain_s3h.sh (2026-11-26): 30 gifts Android re-take on the decoration-free emulator (DECISIONS 9: no camera cutout,
# no rounded corners — the 11-08 take predates the fix). Same script/profile as the 11-08 re-take.
P="@PROJECT@"; L="$P/pipeline/logs/s3"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/gifts"; mkdir -p "$C/out/pre-s3-android"; cp -c "$C/out/gifts.android.en."* "$C/out/pre-s3-android/" 2>/dev/null
cd @PROJECT@/tmessages-beta-private && source Tools/promo-demo/android-env.sh
"$P/pipeline/tools/rec_guard.sh" "$L/gf_and_s3_1.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 1 --seam force --allow-seam --allow-bad-capture --skip-finish --no-install > /dev/null 2>&1
echo "== gifts record exit $? at $(date +%H:%M:%S)"; grep -vE "pushed|non monoton" "$L/gf_and_s3_1.log" | grep -E "rejected|holds in motion|ERROR" | tail -3
cd "$C" && "$PY" ../../tools/finish_clip.py finish --in out/gifts.android.en.cut.mov --out out/gifts.android.en.mp4 --region top --frames 1140 --taps out/gifts.android.en.taps.json --dissolve-to-start 12 --seam force > "$L/gf_and_s3_1.finish.log" 2>&1; grep -E "seam:|wrote" "$L/gf_and_s3_1.finish.log" | head -2
"$PY" ../../tools/finish_clip.py verify --in out/gifts.android.en.mp4 --loop --status-bar android --taps out/gifts.android.en.taps.json --sheet out/gifts.android.en.contact.png > "$L/gf_and_s3_1.verify.log" 2>&1; grep -E "FAIL|all checks|status bar" "$L/gf_and_s3_1.verify.log" | head -5
echo "== chain_s3h done at $(date +%H:%M:%S)"
