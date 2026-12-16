#!/bin/zsh
# Resume only this simulator queue and approved iOS renders.
set -eu
P="${0:A:h}"
cd "$P/../../.."
I="$PWD/.local/locale14/ios"
py="$PWD/.venv/bin/python"
export PATH="$PWD/.local/current/pipeline/bin:${ND_TOOLCHAIN:+$ND_TOOLCHAIN/bin:}$PWD/.venv/bin:/opt/homebrew/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
if [[ -z "${DEVICES:-}" ]]; then
  DEVICES=""
  for device in 1 2 3 4; do
    if [[ -s "$I/dev/$device" ]]; then DEVICES="${DEVICES:+$DEVICES }$device"; fi
  done
fi
if [[ -z "$DEVICES" ]]; then print -u2 "Run rebuild.py device first."; exit 1; fi
export DEVICES
mkdir -p "$I/priority" "$I/feedback"
if pgrep -f "python.*$P/(batch|produce|track|native|replacements|audit15|drain)[.]py" >/dev/null || pgrep -f "Python.*$P/(batch|produce|track|native|replacements|audit15|drain)[.]py" >/dev/null; then
  print -u2 "Review the existing iOS workers before trying to resume."
  exit 1
fi
timestamp=$(date +%Y%m%d-%H%M%S)
for flag in pause pause-render; do
  if [[ -e "$I/$flag" ]]; then mv "$I/$flag" "$I/$flag-$timestamp"; fi
done
for item in "$I"/priority/*.in_progress(N); do
  mv "$item" "${item:r}.json"
done
"$py" "$P/preflight.py" >> "$I/check-resume.log" 2>&1
"$py" -c 'import json,sys;issues=json.load(open(sys.argv[1]));assert not issues,list(issues)[:8]' "$I/preflight.json"
"$py" "$P/replacements.py" save >>"$I/replacements-cast.log" 2>&1
simctl=/Library/Developer/PrivateFrameworks/CoreSimulator.framework/Versions/A/Resources/bin/simctl
for device in ${=DEVICES}; do
  if [[ -e "$I/pause" ]]; then exit 0; fi
  u=$(cat "$I/dev/$device")
  if ! "$simctl" list devices booted | grep -Fq "$u"; then
    "$simctl" bootstatus "$u" -b >"$I/dev/$device.log" 2>&1
    sleep 10
  fi
done
WORKERS=2 WATCH=1 "$py" "$P/produce.py" >>"$I/gather.log" 2>&1 &
WATCH=1 "$py" "$P/audit15.py" >>"$I/audit15b.log" 2>&1 &
"$py" "$P/replacements.py" run >>"$I/replacements-cast.log" 2>&1 &
"$py" "$P/track.py" watch recover >>"$I/track.log" 2>&1 &
while [[ ! -e "$I/pause" ]]; do
  "$py" "$P/batch.py" >>"$I/full4.log" 2>&1
  [[ -e "$I/pause" ]] && break
  sleep 5
  while [[ ! -e "$I/pause" ]]; do
    if "$py" -c 'import json,sys;d=json.load(open(sys.argv[1]));sys.exit(d["counts"]["graded"]!=608)' "$I/progress.json"; then
      exit 0
    fi
    pending=("$I"/priority/*.json(N))
    (( ${#pending} > 0 )) && break
    sleep 15
  done
done
wait
