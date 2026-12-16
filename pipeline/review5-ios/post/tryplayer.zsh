set -eu
cd "$X"
"$W/reviewtest" "$X/stage" "$X/qa/final" >logs/finalref.log 2>&1 & a=$!
./jump "$X/stage" "$X/qa/z2" >logs/finalprev.log 2>&1 & b=$!
./checkplayer "$X/stage" "$X/qa/z3" >logs/finalcuts.log 2>&1
wait "$a"; wait "$b"
