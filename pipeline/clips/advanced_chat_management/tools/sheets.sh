#!/bin/zsh
# sheets.sh <video> <out dir> — stage-2 acceptance sheets of advanced_chat_management (both platforms, 285 frames):
# archive f28-f72 (cards lift and fly into the archive row), tab move f104-f156 (pill, Family slides, page to Family),
# way back f186-f240 (pill back to slot 1, All page from the left), unarchive f224-f284 (cards land, rows make room),
# plus the seam (f0 vs f284) as a difference image.
set -e
V="$1"; O="$2"; mkdir -p "$O"
P="@PROJECT@"
PY="$P/tmessages-beta-private/.scratch/venv/bin/python3"
T="$P/pipeline/tools/tile.py"
$PY $T "$V" 28 72 "$O/archive.png" --cols 9 --width 220 --crop 0,0.25,1,0.85
$PY $T "$V" 104 156 "$O/tabs_top.png" --cols 9 --width 300 --crop 0,0.2,1,0.45
$PY $T "$V" 104 156 "$O/tabs_page.png" --cols 9 --width 180 --step 2
$PY $T "$V" 186 240 "$O/back_top.png" --cols 10 --width 300 --crop 0,0.2,1,0.45
$PY $T "$V" 186 240 "$O/back_page.png" --cols 10 --width 180 --step 2
$PY $T "$V" 224 284 "$O/unarchive.png" --cols 10 --width 200 --crop 0,0.25,1,0.9
