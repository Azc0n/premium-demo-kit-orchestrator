#!/bin/zsh
# chain_s3i.sh (2026-11-26 ~02:45): REFERENCE-REVIEW fixes on iOS — 24 last_seen B (the notes link back) + recompose,
# 15 animated_emoji (real fox pack in the old Fox Emoji slot).
source "@PROJECT@/pipeline/tools/env.sh"
P="$PW"; L="$P/pipeline/logs/s3"; R="$P/telegram-ios-master/tools/promo-demo/paywall/record_ios.sh"; PY="$P/pipeline/.venv/bin/python3"
C="$P/pipeline/clips/last_seen"
"$R" "$C/ios/B" --profile "$C/profile.ios.json" --language en --out "$C/ios/B" --release --normalize "--anchor-beat 3 --anchor-region 20,222,360,22 --still 1.0 --threshold 40 --allow-bad" > "$L/ls_ios_s3_B5.log" 2>&1
echo "== 24 B exit $?"; grep -E "out:|dropped|repeated" "$L/ls_ios_s3_B5.log" | tail -2
python3 - "$C/ios/B" <<'PYEOF'
import json,sys,copy
C=sys.argv[1]; r=json.load(open(C+"/taps.json")); l=json.load(open(C+"/taps.logged.json")); out=copy.deepcopy(r)
for i in (0,2,3): out['taps'][i]['t']=l['taps'][i]['t']
json.dump(out,open(C+"/taps.final.json","w"),indent=1)
PYEOF
cd "$C" && "$PY" ../../tools/finish_clip.py compose --take A=ios/A/take.mp4 --take B=ios/B/take.mp4 --timeline "A:0-448, swap:A@448>B:449-481:up, B:482-958, swap:B@958>A@0:959-975:up, A@0:976-989" --region top --out out/last_seen.ios.en.composed.mkv --taps A=ios/A/taps.json --taps B=ios/B/taps.final.json --taps-out out/last_seen.ios.en.taps.json > "$L/ls_ios_s3.compose5.log" 2>&1
"$PY" ../../tools/finish_clip.py finish --in out/last_seen.ios.en.composed.mkv --out out/last_seen.ios.en.mp4 --region top --frames 990 --taps out/last_seen.ios.en.taps.json --seam force > "$L/ls_ios_s3.finish5.log" 2>&1
"$PY" ../../tools/finish_clip.py verify --in out/last_seen.ios.en.mp4 --loop --status-bar ios --taps out/last_seen.ios.en.taps.json --sheet out/last_seen.ios.en.mp4.contact.png > "$L/ls_ios_s3.verify5.log" 2>&1; grep -E "FAIL|all checks|holds in" "$L/ls_ios_s3.verify5.log" | head -2
"$P/pipeline/tools/ios_take.sh" animated_emoji "$L/ae_ios_s3_2.log" --tries 2 --allow-seam --region bottom --qr-assets "$P/pipeline/clips/animated_emoji/ios" --normalize "--anchor-beat 4 --anchor-region 40,485,280,30 --still 2.5 --threshold 40 --no-retime"
echo "== 15 iOS exit $?"; grep -E "holds in motion: |dropped frames inside" "$L/ae_ios_s3_2.log" | grep -v "^\s*-" | tail -4
echo "== chain_s3i done at $(date +%H:%M:%S)"
