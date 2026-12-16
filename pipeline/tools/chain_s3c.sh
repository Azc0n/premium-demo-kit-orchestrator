#!/bin/zsh
# chain_s3c.sh (2026-11-26 ~00:45): 24 last_seen A + B and 27 infinite_reactions iOS again (safe 60 Hz clamp, still stickers
# not driven, final scroll to the start message).
source "@PROJECT@/pipeline/tools/env.sh"
P="$PW"; L="$P/pipeline/logs/s3"; R="$P/telegram-ios-master/tools/promo-demo/paywall/record_ios.sh"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/last_seen"
"$R" "$C/ios/A" --profile "$C/profile.ios.json" --language en --out "$C/ios/A" --release --normalize "--anchor-beat 1 --still 0.3 --threshold 40" > "$L/ls_ios_s3_A3.log" 2>&1
echo "== last_seen A exit $? at $(date +%H:%M:%S)"; grep -E "error:|raw:|out:|NOT OK|dropped|repeated" "$L/ls_ios_s3_A3.log" | head -6
"$R" "$C/ios/B" --profile "$C/profile.ios.json" --language en --out "$C/ios/B" --release --normalize "--anchor-beat 3 --anchor-region 20,222,360,22 --still 1.0 --threshold 40" > "$L/ls_ios_s3_B3.log" 2>&1
echo "== last_seen B exit $? at $(date +%H:%M:%S)"; grep -E "error:|raw:|out:|NOT OK|dropped|repeated" "$L/ls_ios_s3_B3.log" | head -6
C="$P/pipeline/clips/infinite_reactions"
"$R" "$C/ios" --profile "$C/profile.ios.json" --language en --out "$C/ios" --qr-assets "$C/assets/s3qr" --release --normalize "--still 0.3 --threshold 40 --allow-bad" > "$L/ir_ios_s3_2.log" 2>&1
echo "== infinite_reactions exit $? at $(date +%H:%M:%S)"
F0=$("$PY" "$C/tools/frame0_ios.py" "$C/ios/take.raw.mp4"); echo "frame0 $F0"
python3 "$P/telegram-ios-master/tools/promo-demo/paywall/normalize_take.py" "$C/ios" --frame0 "$F0" --threshold 40 --allow-bad > "$L/ir_ios_s3_2.norm.log" 2>&1; grep -E "raw:|out:|NOT OK|OK$" "$L/ir_ios_s3_2.norm.log" | tail -4
cd "$C" && "$PY" "$P/pipeline/tools/finish_clip.py" finish --in ios/take.mp4 --out out/infinite_reactions.ios.en.mp4 --region top --frames 990 --taps ios/taps.json --seam force > "$L/ir_ios_s3_2.finish.log" 2>&1; grep -E "seam:|wrote" "$L/ir_ios_s3_2.finish.log" | head -3
"$PY" "$P/pipeline/tools/finish_clip.py" verify --in out/infinite_reactions.ios.en.mp4 --loop --status-bar ios --taps ios/taps.json --sheet out/infinite_reactions.ios.en.contact.png > "$L/ir_ios_s3_2.verify.log" 2>&1; grep -E "FAIL|all checks" "$L/ir_ios_s3_2.verify.log" | head -5
echo "== chain_s3c done at $(date +%H:%M:%S)"
