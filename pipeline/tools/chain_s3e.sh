#!/bin/zsh
# chain_s3e.sh (2026-11-26 01:20): 15 animated_emoji iOS and 23 no_ads iOS with maxFrameRate 60.
source "@PROJECT@/pipeline/tools/env.sh"
P="$PW"; T="$P/pipeline/tools"; L="$P/pipeline/logs/s3"
for f in animated_emoji no_ads; do mkdir -p "$P/pipeline/clips/$f/out/pre-s3"; cp -c "$P/pipeline/clips/$f/out/$f.ios.en."* "$P/pipeline/clips/$f/out/pre-s3/" 2>/dev/null; done
"$T/ios_take.sh" animated_emoji "$L/ae_ios_s3_1.log" --tries 2 --allow-seam --region bottom --qr-assets "$P/pipeline/clips/animated_emoji/ios" --normalize "--anchor-beat 4 --anchor-region 40,485,280,30 --still 2.5 --threshold 40 --no-retime"
echo "== animated_emoji exit $? at $(date +%H:%M:%S)"; grep -E "seam:|holds in motion: |dropped|repeated frames inside" "$L/ae_ios_s3_1.log" | grep -v "^\s*-" | tail -8
"$T/ios_take.sh" no_ads "$L/na_ios_s3_1.log" --tries 2 --region bottom --frames 280 --dissolve 12 --normalize "--anchor-beat 1 --anchor-region 0,290,402,260 --still 0.3 --threshold 40"
echo "== no_ads exit $? at $(date +%H:%M:%S)"; grep -E "seam:|holds in motion: |dropped|repeated frames inside" "$L/na_ios_s3_1.log" | grep -v "^\s*-" | tail -8
echo "== chain_s3e done at $(date +%H:%M:%S)"
