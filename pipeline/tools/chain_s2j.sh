#!/bin/zsh
# 2026-11-15 ~07:42: 28 iOS re-take (profile card to the window bottom; frame 0 re-measured by hand afterwards) and
# 23 iOS re-take on a quiet host (row 53). Emulator must be off.
P="@PROJECT@"; T="$P/pipeline/tools"; L="$P/pipeline/logs"
pgrep -f "avd pixel-paywall" >/dev/null && { echo "emulator up: stop"; exit 1; }
"$T/ios_take.sh" peer_colors "$L/pc_ios_s2_2.log" --tries 1 --allow-seam --frames 420 --dissolve 8 --normalize "--frame0 2.6 --still 0.3 --threshold 40 --no-retime"
echo "== 28 ios exit $? $(date +%H:%M:%S)"
"$T/ios_take.sh" no_ads "$L/na_ios_s2_1.log" --tries 2 --region bottom --frames 280 --dissolve 12 --normalize "--anchor-beat 1 --anchor-region 0,290,402,260 --still 0.3 --threshold 40"
echo "== 23 ios exit $? $(date +%H:%M:%S)"; grep -hE "NOT OK|drop: |\[FAIL\]|all checks" "$L/na_ios_s2_1.log" 2>/dev/null | head -10
