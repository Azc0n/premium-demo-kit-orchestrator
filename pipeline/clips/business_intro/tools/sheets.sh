#!/bin/zsh
# sheets.sh <video> <out dir> — stage-2 acceptance sheets of business_intro (540 frames, both platforms): the card pop
# f26-f80, the three switches f106-f156 / f282-f350 / f462-f514 (old card lines first, then the dissolve, then the new
# name and lines — never two texts at once), every 2nd frame; plus the status bar band through the whole clip.
set -e
V="$1"; O="$2"; mkdir -p "$O"
P="@PROJECT@"
PY="$P/tmessages-beta-private/.scratch/venv/bin/python3"
T="$P/pipeline/tools/tile.py"
$PY $T "$V" 26 80 "$O/pop.png" --cols 10 --width 180 --step 2
$PY $T "$V" 106 156 "$O/switch1.png" --cols 9 --width 220 --step 2
$PY $T "$V" 282 350 "$O/switch2.png" --cols 9 --width 220 --step 2
$PY $T "$V" 462 514 "$O/switch3.png" --cols 9 --width 220 --step 2
$PY $T "$V" 0 539 "$O/statusbar.png" --cols 10 --width 300 --step 27 --crop 0,0,1,0.06
