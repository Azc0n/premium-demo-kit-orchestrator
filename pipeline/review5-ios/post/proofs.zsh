set -eu
cd "$X"
"$PY" kit.py >logs/kit.log 2>&1 || { tail -n 5 logs/kit.log;exit 1; }
"$PY" linkkit.py
"$PY" kittest.py
(cd "$PW/pipeline/review5-ios" && "$PY" replay.py all --check > "$X/logs/repcheck.log")
"$PY" seal.py
