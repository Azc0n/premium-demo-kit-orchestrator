#!/bin/bash
# 2026-11-15 ~17:05: 26 wallpapers: ios_build_s2_63 (playEmojiEffect finds the custom-emoji ❤️‍🔥) -> iOS take, re-finish
# with taps.final.json, verify, check_take, local holds. Emulator must be off.
P="@PROJECT@"; L="$P/pipeline/logs"; T="$P/pipeline/tools"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/wallpapers"; S="$P/pipeline/stage2/wallpapers"
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator up: stop"; exit 1; }
"$T/ios_build.sh" "$L/ios_build_s2_63.log"
grep -q "Build completed successfully" "$L/ios_build_s2_63.log" || { echo "IOS BUILD FAILED"; grep -n "error:" "$L/ios_build_s2_63.log" | head -8; exit 1; }
echo "== ios build ok $(date +%H:%M:%S)"
"$T/ios_take.sh" wallpapers "$L/wp_ios_s2_3.log" --tries 2 --frames 930 --qr-assets "$P/telegram-ios-master/tools/promo-demo/qr-studio/assets" --normalize "--anchor-beat 5 --anchor-region 0,54,402,64 --still 0.3 --threshold 40 --no-retime"
echo "== ios take exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks|error:" "$L/wp_ios_s2_3.log" | tail -6
grep -h "playEmojiEffect\|startWallpaperUpload\|renderServer: attached" "$C/ios/autopilot.log" | grep -v "^warmup" | cut -c1-200 | head -4
if [ -f "$C/ios/take.mp4" ]; then
  "$PY" "$T/finish_clip.py" finish --in "$C/ios/take.mp4" --out "$C/out/wallpapers.ios.en.mp4" --region top --frames 930 --taps "$S/ios/taps.final.json" --seam force > "$L/wp_ios_s2_3.finish2.log" 2>&1
  "$PY" "$T/finish_clip.py" verify --in "$C/out/wallpapers.ios.en.mp4" --loop --status-bar ios --taps "$S/ios/taps.final.json" --sheet "$C/out/wallpapers.ios.en.contact.png" 2>&1 | grep -E "\[FAIL\]|all checks" | head -4
  "$PY" "$S/ios/check_take.py" "$C/out/wallpapers.ios.en.mp4" 2>&1 | tail -8
fi
