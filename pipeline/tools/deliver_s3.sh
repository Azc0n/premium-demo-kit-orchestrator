#!/bin/bash
# deliver_s3.sh <NN> <feature> <ios|android>: copy the clip's current output into review-2026-11-26 and review-final
# (APFS clones), update review-final/.sources.tsv, keep a copy in out/delivered-1126c.
P="@PROJECT@"; n="$1"; f="$2"; pl="$3"; C="$P/pipeline/clips/$f/out"; b="${n}_$f.$pl.mp4"
cp -c "$C/$f.$pl.en.mp4" "$P/review-2026-11-26/$b"; cp -c "$C/$f.$pl.en.mp4" "$P/review-final/$b"
mkdir -p "$C/delivered-1126c"; cp -c "$C/$f.$pl.en.mp4" "$C/delivered-1126c/"
grep -v "^$b	" "$P/review-final/.sources.tsv" > /tmp/.src.$$; printf "%s\t2026-11-26\n" "$b" >> /tmp/.src.$$; sort /tmp/.src.$$ > "$P/review-final/.sources.tsv"; rm /tmp/.src.$$
echo "delivered $b"
