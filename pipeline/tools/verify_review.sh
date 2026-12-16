#!/bin/bash
# 2026-11-16: run finish_clip.py verify on every video of a review folder (NN_feature.platform[.draft].mp4) with the
# clip's own taps and region; one log per file plus summary.tsv in pipeline/logs/<folder>-verify/.
# Usage: pipeline/tools/verify_review.sh review-2026-11-16
P="@PROJECT@"; PY="$P/pipeline/.venv/bin/python3"; C="$P/pipeline/clips"
R="$P/${1:?review folder}"; O="$P/pipeline/logs/$(basename "$R")-verify"; mkdir -p "$O/sheets"
: > "$O/summary.tsv"
for f in "$R"/*.mp4 "$R"/drafts/*.mp4; do
  [ -f "$f" ] || continue
  b=$(basename "$f" .mp4); key=${b%.draft}; rest=${key#*_}; feat=${rest%.*}; plat=${rest##*.}
  if [ "$plat" = ios ]; then s="$C/$feat/ios/script.json"; else s="$C/$feat/script.android.json"; fi
  region=$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1])).get('region','top'))" "$s" 2>/dev/null || echo top)
  taps="$C/$feat/out/$feat.$plat.en.taps.json"
  [ "$b" = "26_wallpapers.ios.draft" ] && taps="$P/pipeline/stage2/wallpapers/ios/taps.final.json"
  args=(--in "$f" --loop --sheet "$O/sheets/$b.png")
  [ "$region" = top ] && args+=(--status-bar "$plat")
  [ -f "$taps" ] && args+=(--taps "$taps")
  "$PY" "$P/pipeline/tools/finish_clip.py" verify "${args[@]}" > "$O/$b.txt" 2>&1
  fails=$(grep -h "\[FAIL\]" "$O/$b.txt" | sed 's/^ *\[FAIL\] *//' | tr '\n' ';' | sed 's/;$//')
  printf "%s\t%s\t%s\n" "$b" "${fails:-all pass}" "$([ -f "$taps" ] && echo taps || echo no-taps)" >> "$O/summary.tsv"
done
echo "done $(date +%H:%M:%S): $(wc -l < "$O/summary.tsv") files -> $O/summary.tsv"
