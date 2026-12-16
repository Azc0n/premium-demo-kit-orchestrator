#!/bin/zsh
# chain_s3a.sh (2026-11-25, stage 3): after the Android wallpapers take → emulator off → iOS takes:
# 26 wallpapers (60 Hz cap + inline emoji re-phase), 14 ai_compose (60 Hz cap), 24 last_seen segments A and B (rebuilt).
source "@PROJECT@/pipeline/tools/env.sh"
P="$PW"; T="$P/pipeline/tools"; L="$P/pipeline/logs/s3"; PY="$P/pipeline/.venv/bin/python3"
R="$P/telegram-ios-master/tools/promo-demo/paywall/record_ios.sh"
until ! pgrep -f "[r]ecord_android.py" > /dev/null; do sleep 5; done
echo "== android recorder done at $(date +%H:%M:%S)"
adb -s emulator-5560 emu kill > /dev/null 2>&1
for i in $(seq 1 60); do pgrep -f "[a]vd pixel-paywall" > /dev/null || break; sleep 2; done
echo "== emulator off at $(date +%H:%M:%S)"

# 26 wallpapers iOS (anchor beat 6 = the title tap: beats 0-5 are the t <= 0 commands)
C="$P/pipeline/clips/wallpapers"; S="$P/pipeline/stage2/wallpapers/ios"
"$T/ios_take.sh" wallpapers "$L/wp_ios_s3_1.log" --tries 2 --frames 930 --qr-assets "$P/telegram-ios-master/tools/promo-demo/qr-studio/assets" \
  --normalize "--anchor-beat 6 --anchor-region 0,54,402,64 --still 0.3 --threshold 40 --no-retime"
echo "== wallpapers ios exit $? at $(date +%H:%M:%S)"
if [ -f "$C/ios/take.mp4" ]; then
  "$PY" "$T/finish_clip.py" finish --in "$C/ios/take.mp4" --out "$C/out/wallpapers.ios.en.mp4" --region top --frames 930 --taps "$S/taps.final.json" --seam force > "$L/wp_ios_s3_1.finish2.log" 2>&1
  "$PY" "$T/finish_clip.py" verify --in "$C/out/wallpapers.ios.en.mp4" --loop --status-bar ios --taps "$S/taps.final.json" --sheet "$C/out/wallpapers.ios.en.contact.png" > "$L/wp_ios_s3_1.verify2.log" 2>&1
  grep -E "\[FAIL\]|all checks" "$L/wp_ios_s3_1.verify2.log" | head -6
  "$PY" "$S/check_take.py" "$C/out/wallpapers.ios.en.mp4" > "$L/wp_ios_s3_1.check.log" 2>&1; tail -8 "$L/wp_ios_s3_1.check.log"
  "$PY" "$T/local_holds.py" "$C/out/wallpapers.ios.en.mp4" --first 0 --last 929 --scale 1 > "$L/wp_ios_s3_1.holds.log" 2>&1; tail -5 "$L/wp_ios_s3_1.holds.log"
  mkdir -p "$C/out/s3-ios-take1"; cp "$C/out/wallpapers.ios.en.mp4" "$C/out/wallpapers.ios.en.contact.png" "$C/ios/take.mp4" "$C/ios/autopilot.log" "$C/out/s3-ios-take1/" 2>/dev/null
fi

# 14 ai_compose iOS
"$T/ios_take.sh" ai_compose "$L/ac_ios_s3_1.log" --tries 2 --allow-seam --normalize "--anchor-beat 3 --anchor-region 60,535,280,35 --still 1.0 --no-retime"
echo "== ai_compose ios exit $? at $(date +%H:%M:%S)"
grep -E "\[FAIL\]|all checks|holds in motion" "$L/ac_ios_s3_1.log" | tail -6

# 24 last_seen iOS segments (compose by hand afterwards)
C="$P/pipeline/clips/last_seen"
"$R" "$C/ios/A" --profile "$C/profile.ios.json" --language en --out "$C/ios/A" --release --normalize "--anchor-beat 1 --still 0.3 --threshold 40" > "$L/ls_ios_s3_A1.log" 2>&1
echo "== last_seen A exit $? at $(date +%H:%M:%S)"; tail -4 "$L/ls_ios_s3_A1.log"
"$R" "$C/ios/B" --profile "$C/profile.ios.json" --language en --out "$C/ios/B" --release --normalize "--anchor-beat 3 --anchor-region 20,222,360,22 --still 1.0 --threshold 40" > "$L/ls_ios_s3_B1.log" 2>&1
echo "== last_seen B exit $? at $(date +%H:%M:%S)"; tail -4 "$L/ls_ios_s3_B1.log"
echo "== chain_s3a done at $(date +%H:%M:%S)"
