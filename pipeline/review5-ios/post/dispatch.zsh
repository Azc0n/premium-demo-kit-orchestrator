set -eu
cd "$X"
label=$1;shift
REDO=1 COUNT=${COUNT:-1} nice -n 14 "$PY" -u batch.py "$@" > "logs/$label.log" 2>&1
tail -5 "logs/$label.log"
