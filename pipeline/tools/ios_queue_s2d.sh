#!/bin/zsh
# iOS re-takes after ios_queue_s2b (2026-11-15 ~04:20): 15 with its emoji packs (--qr-assets), 14 again (random repeats).
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"
adb -s emulator-5560 emu kill >/dev/null 2>&1
run() { echo "== $1 start $(date +%H:%M:%S)"; "$T/ios_take.sh" "$@"; echo "== $1 exit $? $(date +%H:%M:%S)"; grep -h "seam:" "$2" | head -1; grep -hE "NOT OK|\[FAIL\]|all checks|verify passed|verify did NOT" "$2" "$2.verify" 2>/dev/null | tail -3; }
run animated_emoji "$L/ae_ios_s2_2.log" --tries 2 --allow-seam --region bottom --qr-assets "$P/pipeline/clips/animated_emoji/ios" --normalize "--anchor-beat 2 --anchor-region 40,485,280,30 --still 1.0 --threshold 40 --no-retime"
run ai_compose "$L/ac_ios_s2_2.log" --tries 3 --allow-seam --normalize "--anchor-beat 3 --anchor-region 60,535,280,35 --still 1.0 --no-retime"
run translations "$L/tr_ios_s2_2.log" --tries 2 --frames 540 --dissolve 12 --normalize "--anchor-beat 1 --anchor-region 30,320,300,200 --still 0.5 --threshold 40 --no-retime"
run faster_download "$L/fd_ios_s2_2.log" --tries 3 --allow-seam --frames 540 --normalize "--anchor-beat 2 --anchor-region 10,112,250,60 --still 0.5 --threshold 40 --no-retime"
