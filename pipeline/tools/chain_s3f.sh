#!/bin/zsh
# chain_s3f.sh (2026-11-26 ~01:30): Q14 09 business_links iOS (pop 0.3 s later) and Q13 08 business_intro iOS (pastel).
source "@PROJECT@/pipeline/tools/env.sh"
P="$PW"; L="$P/pipeline/logs/s3"; R="$P/telegram-ios-master/tools/promo-demo/paywall/record_ios.sh"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/business_links"; mkdir -p "$C/out/pre-s3"; cp -c "$C/out/business_links.ios.en."* "$C/out/pre-s3/" 2>/dev/null
"$R" "$C/ios" --profile "$C/profile.ios.json" --strings "$C/ios/en-fixes.strings" --language en --out "$C/ios" --release --loop --normalize "--anchor-beat 3 --anchor-region 0,330,402,60 --no-retime" > "$L/bl_ios_s3_1.log" 2>&1
echo "== 09 record exit $?"; grep -E "raw:|out:|NOT OK|dropped|repeated" "$L/bl_ios_s3_1.log" | head -4
cd "$C" && "$PY" ../../tools/finish_clip.py finish --in ios/take.mp4 --out out/business_links.ios.en.mp4 --region top --taps ios/taps.json --seam force > "$L/bl_ios_s3_1.finish.log" 2>&1; grep -E "seam:" "$L/bl_ios_s3_1.finish.log" | head -1
"$PY" ../../tools/finish_clip.py verify --in out/business_links.ios.en.mp4 --loop --status-bar ios --taps ios/taps.json --sheet out/business_links.ios.en.contact.png > "$L/bl_ios_s3_1.verify.log" 2>&1; grep -E "FAIL|all checks" "$L/bl_ios_s3_1.verify.log" | head -3
C="$P/pipeline/clips/business_intro"; mkdir -p "$C/out/pre-s3"; cp -c "$C/out/business_intro.ios.en."* "$C/out/pre-s3/" 2>/dev/null
"$R" "$C/ios" --profile "$C/profile.ios.json" --language en --out "$C/ios" --release --loop --normalize "--anchor-beat 3 --anchor-offset 0.142 --anchor-region 0,40,402,80 --no-retime" > "$L/bi_ios_s3_1.log" 2>&1
echo "== 08 record exit $?"; grep -E "raw:|out:|NOT OK|dropped|repeated" "$L/bi_ios_s3_1.log" | head -4
cd "$C" && "$PY" ../../tools/finish_clip.py finish --in ios/take.mp4 --out out/business_intro.ios.en.mp4 --region top --taps ios/taps.json --seam force > "$L/bi_ios_s3_1.finish.log" 2>&1; grep -E "seam:" "$L/bi_ios_s3_1.finish.log" | head -1
"$PY" ../../tools/finish_clip.py verify --in out/business_intro.ios.en.mp4 --loop --status-bar ios --taps ios/taps.json --sheet out/business_intro.ios.en.contact.png > "$L/bi_ios_s3_1.verify.log" 2>&1; grep -E "FAIL|all checks" "$L/bi_ios_s3_1.verify.log" | head -3
echo "== chain_s3f done at $(date +%H:%M:%S)"
