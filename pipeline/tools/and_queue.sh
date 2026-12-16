#!/bin/bash
# and_queue.sh <log prefix> <feature>... : Android takes one after another (rec_guard watchdog, 2 retries each),
# after waiting for any running record_android.py. Writes <log prefix><feature>.log per clip.
P="@PROJECT@"
cd "$P/tmessages-beta-private"
export ANDROID_SERIAL=emulator-5560
source Tools/promo-demo/android-env.sh
prefix="$1"; shift
while pgrep -f "[r]ecord_android.py" >/dev/null; do sleep 5; done
for f in "$@"; do
  xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
  log="${prefix}${f}.log"
  "$P/pipeline/tools/rec_guard.sh" "$log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$P/pipeline/clips/$f" --profile profile.android.json --lang en --retries 2 --seam check > /dev/null 2>&1
  echo "== $f exit $? at $(date +%H:%M:%S)"
  grep -v "non monotonically" "$log" | grep -E "rejected|all checks|FAIL|seam:" | tail -4
done
