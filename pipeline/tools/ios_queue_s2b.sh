#!/bin/zsh
# Stage-2 iOS takes queued 2026-11-15 ~03:20 (emulator must be off; no builds). One line per clip; logs in pipeline/logs.
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"
adb -s emulator-5560 emu kill >/dev/null 2>&1; sleep 5
# 21 saved_tags code (both platforms, applied 03:35) — built here, between the Android and the iOS takes (no takes run)
echo "== builds start $(date +%H:%M:%S)"
( cd "$P/tmessages-beta-private" && export ANDROID_SERIAL=emulator-5560 && source Tools/promo-demo/android-env.sh && ./gradlew -q -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$L/and_build_s2_38.log" 2>&1; echo "build exit $?" >> "$L/and_build_s2_38.log" ) &
"$T/ios_build.sh" "$L/ios_build_s2_50.log"; wait
echo "== builds done $(date +%H:%M:%S)"; tail -1 "$L/and_build_s2_38.log"; grep -c "error:" "$L/ios_build_s2_50.log"; grep -q "Build completed successfully" "$L/ios_build_s2_50.log" || { echo "IOS BUILD FAILED: no iOS takes"; exit 1; }
run() { echo "== $1 start $(date +%H:%M:%S)"; "$T/ios_take.sh" "$@"; echo "== $1 exit $? $(date +%H:%M:%S)"; grep -h "seam:" "$2" | head -1; grep -hE "\[FAIL\]|all checks|verify passed|verify FAILED" "$2" "$2.verify" 2>/dev/null | tail -3; }
run ai_compose "$L/ac_ios_s2_1.log" --tries 2 --allow-seam --normalize "--anchor-beat 3 --anchor-region 60,535,280,35 --still 1.0 --no-retime"
run animated_emoji "$L/ae_ios_s2_1.log" --tries 2 --allow-seam --region bottom --normalize "--anchor-beat 2 --anchor-region 40,485,280,30 --still 1.0 --threshold 40 --no-retime"
run effects "$L/ef_ios_s2_1.log" --tries 2 --dissolve 16 --normalize "--anchor-beat 0 --still 1.0 --no-retime"
run faster_download "$L/fd_ios_s2_1.log" --tries 2 --allow-seam --frames 540 --normalize "--anchor-beat 2 --anchor-region 10,112,250,60 --still 0.5 --threshold 40 --no-retime"
run translations "$L/tr_ios_s2_1.log" --tries 2 --frames 540 --dissolve 12 --normalize "--anchor-beat 1 --anchor-region 30,320,300,200 --still 0.5 --threshold 40 --no-retime"
# 20 message_privacy (DECISIONS 50, iOS items all in take C): new take C, the stage-1 take S reused, cube compose, finish
C="$P/pipeline/clips/message_privacy"; PYT="$P/pipeline/.venv/bin/python3"; T2="$P/telegram-ios-master"
echo "== message_privacy C start $(date +%H:%M:%S)"
"$T2/tools/promo-demo/paywall/record_ios.sh" "$C/ios/C" --profile "$C/profile.ios.json" --language en --out "$C/ios/C" --release --normalize "--anchor-beat 1 --anchor-region 0,480,402,123 --threshold 40" > "$L/mp_ios_s2_C1.log" 2>&1
echo "record exit $?"
cd "$C" && "$PYT" ../../tools/finish_clip.py compose --take S=ios/S/take.mp4 --take C=ios/C/take.mp4 --taps S=ios/S/taps.json --taps C=ios/C/taps.json \
  --timeline "S:0-59,cube:S>C:60-90:left,C:91-179,cube:C>S:180-210:right,S:211-262,S@270:263-295,S:296-389,cube:S@389>C:390-421:left,C:422-959,cube:C>S@0:960-989:right" \
  --region top --out out/message_privacy.ios.en.composed.mkv --taps-out out/message_privacy.ios.en.taps.json >> "$L/mp_ios_s2_C1.log" 2>&1
echo "compose exit $?"
"$PYT" ../../tools/finish_clip.py finish --in out/message_privacy.ios.en.composed.mkv --out out/message_privacy.ios.en.mp4 --region top --frames 990 --taps out/message_privacy.ios.en.taps.json --seam force >> "$L/mp_ios_s2_C1.log" 2>&1
echo "finish exit $?"
"$PYT" ../../tools/finish_clip.py verify --in out/message_privacy.ios.en.mp4 --loop --status-bar ios --taps out/message_privacy.ios.en.taps.json --sheet out/message_privacy.ios.en.mp4.contact.png > "$L/mp_ios_s2_C1.verify" 2>&1
grep -E "\[FAIL\]|all checks" "$L/mp_ios_s2_C1.verify" | tail -3
# 21 saved_tags iOS (DECISIONS 51): record + finish (3 rings may need the stage-1 hand corrections afterwards: BRIEF.md)
run saved_tags "$L/st_ios_s2_1.log" --tries 1 --allow-seam --frames 601 --normalize "--threshold 40"
