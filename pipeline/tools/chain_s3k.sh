#!/bin/zsh
# chain_s3k.sh (2026-11-26 ~12:20): polish re-takes of iOS clips with verify holds (04 away_message f54, 06 profile_badge
# f193); output kept only if verify is cleaner (the caller compares).
source "@PROJECT@/pipeline/tools/env.sh"
P="$PW"; T="$P/pipeline/tools"; L="$P/pipeline/logs/s3"
for f in away_message profile_badge; do mkdir -p "$P/pipeline/clips/$f/out/pre-s3k"; cp -c "$P/pipeline/clips/$f/out/$f.ios.en."* "$P/pipeline/clips/$f/out/pre-s3k/" 2>/dev/null; done
"$T/ios_take.sh" away_message "$L/am_ios_s3k.log" --tries 3 --allow-seam --normalize "--anchor-beat 3 --anchor-region 0,520,402,83 --still 0.15"
echo "== 04 exit $?"; grep -E "holds in motion: |all checks" "$L/am_ios_s3k.log" | grep -v "^\s*-" | tail -3
"$T/ios_take.sh" profile_badge "$L/pb_ios_s3k.log" --tries 3 --normalize "--anchor-beat 2 --anchor-region 0,40,402,80 --no-retime"
echo "== 06 exit $?"; grep -E "holds in motion: |all checks" "$L/pb_ios_s3k.log" | grep -v "^\s*-" | tail -3
echo "== chain_s3k done"
