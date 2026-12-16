#!/usr/bin/env bash
# Find unused drawables/mipmaps/raw resources in TMessagesProj.
# Caveats:
#  - Misses dynamic refs via getIdentifier("name", "drawable", pkg).
#  - Misses refs that build names via string concat.
#  - Treats a resource as USED if referenced in any java/kt/xml under TMessagesProj/src.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RES="$ROOT/TMessagesProj/src/main/res"
SRC="$ROOT/TMessagesProj/src"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Run one audit for a given res category (drawable|mipmap|raw).
# $1 = label printed in output
# $2 = res folder name pattern (e.g. 'drawable*', 'mipmap*', 'raw*')
# $3 = code ref alternation (e.g. 'drawable|mipmap' or 'raw')
# $4 = file ext regex (e.g. 'png|webp|jpg|jpeg|xml|gif' or '.+')
audit() {
  local label="$1"
  local dir_glob="$2"
  local code_alt="$3"
  local ext_re="$4"

  local all="$TMP/${label}_all.txt"
  local code="$TMP/${label}_code.txt"
  local xml="$TMP/${label}_xml.txt"
  local used="$TMP/${label}_used.txt"
  local unused="$TMP/${label}_unused.txt"

  find "$RES" -type d -name "$dir_glob" -print0 \
    | xargs -0 -I {} find {} -maxdepth 1 -type f \
    | grep -E "\.($ext_re)\$" \
    | sed -E -e 's#.*/##' -e 's#\.9\.png$##' -e "s#\.($ext_re)\$##" \
    | sort -u > "$all"

  find "$SRC" -type f \( -name '*.java' -o -name '*.kt' \) -print0 \
    | xargs -0 grep -hoE "R\.($code_alt)\.[A-Za-z0-9_]+" \
    | sed -E "s#R\.($code_alt)\.##" \
    > "$code" || true

  find "$SRC" -type f -name '*.xml' -print0 \
    | xargs -0 grep -hoE "@($code_alt)/[A-Za-z0-9_]+" \
    | sed -E "s#@($code_alt)/##" \
    > "$xml" || true

  cat "$code" "$xml" | sort -u > "$used"
  comm -23 "$all" "$used" > "$unused"

  echo "=== $label ==="
  echo "Total: $(wc -l < "$all" | tr -d ' ')  Refs: $(wc -l < "$used" | tr -d ' ')  Unused: $(wc -l < "$unused" | tr -d ' ')"
  cat "$unused"
  echo
}

audit drawable 'drawable*' 'drawable|mipmap' 'png|webp|jpg|jpeg|xml|gif'
audit mipmap   'mipmap*'   'drawable|mipmap' 'png|webp|jpg|jpeg|xml|gif'
audit raw      'raw*'      'raw'             'agsl|glsl|js|json|mp3|ogg|wav|mp4|webm|webp|png|xml|html|txt|bin|dat|gz|gzip|ttf|svg|tgs|tflite|so'
