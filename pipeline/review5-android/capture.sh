#!/bin/bash
set -u
cd "$W"
source "$P/pipeline/tools/env.sh"
export ANDROID_SERIAL=emulator-$1
shift
mkdir -p logs
for job in "$@"; do 
  f="${job%:*}"; t="${job#*:}"; [[ "$t" = "$f" ]] && t=''
  profile=profile.android.json
  [[ "$t" == "A" || "$t" == "B" ]] && profile="profile.android.$t.json"
  [[ "$t" == "S" ]] && profile="profile.owner.android.json"
  echo "$(date +%H:%M:%S) $ANDROID_SERIAL $job starting" | tee -a status.log
  timeout 590 "$P/pipeline/.venv/bin/python3" "$W/record.py" "$W/clips/$f" --profile "$profile" --lang "en$t" --no-install --skip-finish --max-load 500 --retries 0 > "logs/$f$t.txt" 2>&1
  rc=$?
  echo "$(date +%H:%M:%S) $ANDROID_SERIAL $job finished $rc" | tee -a status.log
  if [ "$rc" -ne 0 ]; then tail -6 "logs/$f$t.txt"; exit "$rc"; fi
done
