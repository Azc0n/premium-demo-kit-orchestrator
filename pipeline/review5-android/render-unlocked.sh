#!/bin/bash
set -euo pipefail
cd "$W"
job=$1;f=${job%:*};t=${job#*:};if [[ "$t" == "$f" ]];then t='';fi
stem="$f.android.en$t"
nice -n 11 python3 normalize.py "clips/$f/out/$stem.take.json" >"logs/norm-$stem.txt" 2>&1 || { tail -8 "logs/norm-$stem.txt";exit 1; }
if [[ "$f" = more_upload ]];then python3 preroll.py >logs/preroll.txt;fi
if [[ "$f" = message_privacy* || "$f" = last_seen ]];then [[ $(ls clips/$f/out/*cut.mov|wc -l) -eq 2 ]] || exit 0;fi
nice -n 11 python3 finalize.py "$f" >"logs/finish-$f.txt" 2>&1 || { tail -8 "logs/finish-$f.txt";exit 1; }
grep -E 'FAIL|all checks|seam:' "logs/finish-$f.txt"|cut -c1-135
echo "$(date +%H:%M:%S) $job done"
