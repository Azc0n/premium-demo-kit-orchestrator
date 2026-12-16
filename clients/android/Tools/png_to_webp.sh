#!/usr/bin/env bash
# Convert PNG drawables/mipmaps to WebP in place — strictly lossless.
# Rules:
#  - Skips .9.png (AAPT does not support WebP 9-patch).
#  - Lossless only, max compression effort, no metadata, exact pixels preserved.
#  - Keeps WebP only if strictly smaller than the source PNG.
#  - On replace: removes original PNG, writes <name>.webp next to it.
#  - Default: dry run. Pass --apply to actually delete/rename.
#
# Usage:
#   scripts/png_to_webp.sh                # dry run
#   scripts/png_to_webp.sh --apply        # write changes
#   scripts/png_to_webp.sh --apply --root path/to/dir

set -euo pipefail

APPLY=0
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)/TMessagesProj/src/main/res"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) APPLY=1; shift;;
    --root) ROOT_DIR="$2"; shift 2;;
    -h|--help) sed -n '2,16p' "$0"; exit 0;;
    *) echo "unknown arg: $1" >&2; exit 2;;
  esac
done

if ! command -v cwebp >/dev/null 2>&1; then
  echo "cwebp not found. brew install webp" >&2
  exit 1
fi

[[ -d "$ROOT_DIR" ]] || { echo "no dir: $ROOT_DIR" >&2; exit 1; }

total=0; converted=0; skipped_bigger=0; skipped_9p=0; bytes_saved=0

while IFS= read -r -d '' png; do
  total=$((total+1))
  if [[ "$png" == *.9.png ]]; then
    skipped_9p=$((skipped_9p+1))
    continue
  fi

  webp="${png%.png}.webp"
  tmp="$(mktemp -t png2webp.XXXXXX.webp)"

  # -z 9: max-effort lossless preset
  # -exact: preserve RGB under fully-transparent pixels (true lossless)
  # -mt: multithreaded
  # cwebp does not copy PNG metadata (tEXt/ICC/...) unless -metadata is passed
  if ! cwebp -quiet -z 9 -pass 10 -exact -mt "$png" -o "$tmp" 2>/dev/null; then
    rm -f "$tmp"
    continue
  fi

  png_size=$(stat -f%z "$png")
  webp_size=$(stat -f%z "$tmp")

  if (( webp_size < png_size )); then
    saved=$((png_size - webp_size))
    bytes_saved=$((bytes_saved + saved))
    converted=$((converted+1))
    if (( APPLY == 1 )); then
      mv "$tmp" "$webp"
      rm -f "$png"
    else
      rm -f "$tmp"
    fi
    pct=$(( saved * 100 / png_size ))
    printf '  -%4d%%  %s\n' "$pct" "${png#$ROOT_DIR/}"
  else
    skipped_bigger=$((skipped_bigger+1))
    rm -f "$tmp"
  fi
done < <(find "$ROOT_DIR" -type d -name 'drawable*' -print0 \
           | xargs -0 -I {} find {} -type f -name '*.png' -print0)

echo
echo "scanned:         $total"
echo "converted:       $converted"
echo "skipped 9-patch: $skipped_9p"
echo "skipped bigger:  $skipped_bigger"
hr_saved=$(awk -v b="$bytes_saved" 'BEGIN{ printf "%.2f MB", b/1048576 }')
echo "bytes saved:     $bytes_saved ($hr_saved)"
if (( APPLY == 0 )); then
  echo "(dry run — re-run with --apply to write changes)"
fi
