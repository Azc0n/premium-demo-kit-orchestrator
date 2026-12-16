#!/bin/bash
# compare_review.sh <review folder> [previous review folder]: compare_ref.py for every NN_feature.platform.mp4 of a review
# folder against the supplied reference and the previous delivery; text summary in pipeline/logs/s3/compare/summary.txt.
P="@PROJECT@"; source "$P/pipeline/tools/env.sh"
R="$P/${1:?folder}"; O="$P/${2:-review-2026-11-16}"; S="$P/pipeline/logs/s3/compare"; mkdir -p "$S"; : > "$S/summary.txt"
for f in "$R"/*.mp4; do
  b=$(basename "$f" .mp4); rest=${b#*_}; feat=${rest%.*}; plat=${rest##*.}
  prev="$O/$b.mp4"; args=(); [ -f "$prev" ] && args=(--prev "$prev")
  { echo "=== $b"; nice -n 10 "$P/pipeline/.venv/bin/python3" "$P/pipeline/tools/compare_ref.py" "$feat" "$plat" --new "$f" "${args[@]}" --out "$S/$b.png" 2>&1; } >> "$S/summary.txt"
done
echo done
