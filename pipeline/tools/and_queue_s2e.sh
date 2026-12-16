#!/bin/bash
# 24 last_seen take B (retry; the adb install failed) + compose; 28 peer_colors (🦊 in the zoomed copy). 2026-11-15 ~05:20.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"
cd "$P/tmessages-beta-private"; export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh
C="$P/pipeline/clips/last_seen"
xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
"$P/pipeline/tools/rec_guard.sh" "$L/s2q4_last_seen_B.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.B.json --lang enB --retries 2 --seam none > /dev/null 2>&1
echo "== last_seen B record exit $? at $(date +%H:%M:%S)"; ls -la "$C/out/last_seen.android.enB.cut.mov" | cut -c30-120
(cd "$C" && "$PY" ../../tools/finish_clip.py compose --take A=out/last_seen.android.enA.cut.mov --take B=out/last_seen.android.enB.cut.mov \
  --timeline "A:0-448, swap:A@448>B:449-481:up, B:482-958, swap:B@958>A@0:959-975:up, A@0:976-989" --region top \
  --out out/last_seen.android.en.composed.mkv --taps A=out/last_seen.android.enA.taps.json --taps B=out/last_seen.android.enB.taps.json \
  --taps-out out/last_seen.android.en.taps.json > "$L/s2q4_last_seen.finish.log" 2>&1
 "$PY" ../../tools/finish_clip.py finish --in out/last_seen.android.en.composed.mkv --out out/last_seen.android.en.mp4 --region top --frames 990 --taps out/last_seen.android.en.taps.json --seam force >> "$L/s2q4_last_seen.finish.log" 2>&1
 "$PY" ../../tools/finish_clip.py verify --in out/last_seen.android.en.mp4 --loop --status-bar android --taps out/last_seen.android.en.taps.json --sheet out/last_seen.android.en.mp4.contact.png > "$L/s2q4_last_seen.verify.log" 2>&1)
echo "== last_seen finished"; grep -E "\[FAIL\]|all checks" "$L/s2q4_last_seen.verify.log" | tail -3
C="$P/pipeline/clips/peer_colors"
"$P/pipeline/tools/rec_guard.sh" "$L/s2q4_peer_colors.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --seam none --skip-finish > /dev/null 2>&1
echo "== peer_colors record exit $? at $(date +%H:%M:%S)"
(cd "$C" && "$PY" ../../tools/finish_clip.py finish --in out/peer_colors.android.en.cut.mov --out out/peer_colors.android.en.mp4 --region top --frames 420 --taps out/peer_colors.android.en.taps.json --dissolve-to-start 8 --seam force > "$L/s2q4_peer_colors.finish.log" 2>&1
 "$PY" ../../tools/finish_clip.py verify --in out/peer_colors.android.en.mp4 --loop --status-bar android --taps out/peer_colors.android.en.taps.json --sheet out/peer_colors.android.en.mp4.contact.png > "$L/s2q4_peer_colors.verify.log" 2>&1)
echo "== peer_colors finished"; grep -E "\[FAIL\]|all checks" "$L/s2q4_peer_colors.verify.log" | tail -3
