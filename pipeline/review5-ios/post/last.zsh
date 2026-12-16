set -eu
cd "$X"
[[ "$(grep -c ' ok$' ${LASTLOG:-logs/rich23c.log})" == ${EXPECTED:-2} ]] || exit 9
"$PY" selection.py >logs/selection.log
zsh tryplayer.zsh >logs/playertest.log 2>&1 & pp=$!
env W="$X" JOBS=3 nice -n 12 "$PY" checkstage.py >logs/verify.log 2>&1 & cc=$!
"$PY" palettes.py >logs/bg-final.log 2>&1 & bg=$!
J=2 nice -n 17 "$PY" scan.py new >logs/newscan.log 2>&1
J=2 nice -n 16 "$PY" sparkle.py >logs/sparkle.log 2>&1
"$PY" compare6.py >logs/compare.log
wait "$cc";wait "$bg";wait "$pp"
tail -n 1 logs/{selection,verify,finalref,finalprev,finalcuts}.log
