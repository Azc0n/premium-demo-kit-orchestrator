#!/bin/zsh
# chain_s3b.sh (2026-11-26 00:30, stage 3): iOS takes 24 last_seen A + B (itemListScroll, demoNow) and 27 infinite_reactions
# (packs s3qr, contentBelowExpandedReactions, fadeReactionEffects, seam phases). Emulator must be off.
source "@PROJECT@/pipeline/tools/env.sh"
P="$PW"; L="$P/pipeline/logs/s3"; R="$P/telegram-ios-master/tools/promo-demo/paywall/record_ios.sh"
C="$P/pipeline/clips/last_seen"
"$R" "$C/ios/A" --profile "$C/profile.ios.json" --language en --out "$C/ios/A" --release --normalize "--anchor-beat 1 --still 0.3 --threshold 40" > "$L/ls_ios_s3_A2.log" 2>&1
echo "== last_seen A exit $? at $(date +%H:%M:%S)"; grep -E "error:|raw:|out:|NOT OK|dropped|repeated" "$L/ls_ios_s3_A2.log" | head -6
"$R" "$C/ios/B" --profile "$C/profile.ios.json" --language en --out "$C/ios/B" --release --normalize "--anchor-beat 3 --anchor-region 20,222,360,22 --still 1.0 --threshold 40" > "$L/ls_ios_s3_B2.log" 2>&1
echo "== last_seen B exit $? at $(date +%H:%M:%S)"; grep -E "error:|raw:|out:|NOT OK|dropped|repeated" "$L/ls_ios_s3_B2.log" | head -6
C="$P/pipeline/clips/infinite_reactions"
"$R" "$C/ios" --profile "$C/profile.ios.json" --language en --out "$C/ios" --qr-assets "$C/assets/s3qr" --release --normalize "--still 0.3 --threshold 40 --allow-bad" > "$L/ir_ios_s3_1.log" 2>&1
echo "== infinite_reactions exit $? at $(date +%H:%M:%S)"; grep -E "error:|raw:|out:|NOT OK|dropped|repeated|anchor" "$L/ir_ios_s3_1.log" | head -8
echo "== chain_s3b done at $(date +%H:%M:%S)"
